from typing import TypedDict, List, Optional, Annotated
from langgraph.graph import StateGraph, END
import operator
import time
from langchain_groq import ChatGroq
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.services.retrieval import RetrievalService
from app.services.reranker import RerankerService
from app.services.query_rewriter import QueryRewriter
from app.services.citation import CitationService
from app.services.memory import MemoryService
from app.services.guardrails import GuardrailsService
from app.models.chunk import Chunk
from app.models.document import Document
from app.config import settings


class AgentState(TypedDict):
    query: str
    session_id: str
    document_ids: List[int]
    rewritten_queries: List[str]
    retrieved_chunks: List[dict]
    reranked_chunks: List[dict]
    intent: str
    answer: str
    citations: List[dict]
    messages: Annotated[List[dict], operator.add]
    db: AsyncSession
    guardrails_passed: bool
    guardrails_reason: str


def guardrails_check_node(state: AgentState) -> AgentState:
    """Check guardrails before processing the query."""
    guardrails = GuardrailsService()
    is_safe, reason = guardrails.check_all(state["query"])
    
    state["guardrails_passed"] = is_safe
    state["guardrails_reason"] = reason
    
    if not is_safe:
        state["answer"] = "Your query could not be processed. Please rephrase."
        state["citations"] = []
    
    return state


def classify_intent_node(state: AgentState) -> AgentState:
    """Classify if query needs document search or is general conversation."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    prompt = f"""Classify the following query as either "document_query" or "chitchat".
- "document_query": The query requires searching through uploaded documents to answer
- "chitchat": The query is general conversation, greeting, or doesn't need document search

Query: {state["query"]}

Return only the classification:"""
    
    response = llm.invoke(prompt)
    intent = response.content.strip().lower()
    state["intent"] = intent if intent in ["document_query", "chitchat"] else "chitchat"
    return state


def rewrite_query_node(state: AgentState) -> AgentState:
    """Rewrite/expand the query for better retrieval."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    query_rewriter = QueryRewriter()
    rewritten_queries = query_rewriter.rewrite_query(state["query"])
    state["rewritten_queries"] = rewritten_queries
    return state


def hybrid_retrieve_node(state: AgentState) -> AgentState:
    """Perform hybrid retrieval using rewritten queries."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    retrieval_service = RetrievalService()
    all_chunks = []
    
    for query in state["rewritten_queries"]:
        chunks = retrieval_service.hybrid_retrieve(
            state["db"],
            query,
            document_ids=state.get("document_ids")
        )
        all_chunks.extend(chunks)
    
    # Deduplicate chunks by ID
    seen_ids = set()
    unique_chunks = []
    for chunk in all_chunks:
        if chunk.id not in seen_ids:
            seen_ids.add(chunk.id)
            unique_chunks.append(chunk)
    
    state["retrieved_chunks"] = unique_chunks
    return state


def rerank_node(state: AgentState) -> AgentState:
    """Rerank retrieved chunks using CrossEncoder."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    reranker_service = RerankerService()
    reranked_chunks = reranker_service.rerank(
        state["query"],
        state["retrieved_chunks"],
        top_k=settings.TOP_K_RERANK
    )
    state["reranked_chunks"] = reranked_chunks
    return state


def check_sufficiency_node(state: AgentState) -> AgentState:
    """Check if retrieved context is sufficient to answer the query."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    if not state["reranked_chunks"]:
        # No chunks retrieved, return "I don't know" response
        state["answer"] = "I don't have enough information in the provided documents to answer this question."
        state["citations"] = []
        state["is_sufficient"] = False
        return state
    
    # Check if chunks are relevant
    context = "\n\n".join([chunk.content for chunk in state["reranked_chunks"]])
    
    llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    prompt = f"""Given the question and context, determine if the context contains sufficient information to answer the question.
Return "sufficient" or "insufficient".

Question: {state["query"]}

Context: {context[:2000]}

Answer:"""
    
    response = llm.invoke(prompt)
    result = response.content.strip().lower()
    state["is_sufficient"] = result == "sufficient"
    
    # If insufficient, return "I don't know" response
    if not state["is_sufficient"]:
        state["answer"] = "I don't have enough information in the provided documents to answer this question."
        state["citations"] = []
    
    return state


def generate_answer_node(state: AgentState) -> AgentState:
    """Generate answer with citations from retrieved chunks."""
    # Skip if guardrails failed
    if not state.get("guardrails_passed", True):
        return state
    
    citation_service = CitationService()
    
    result = citation_service.generate_answer_with_citations(
        state["query"],
        state["reranked_chunks"],
        {},  # Empty dict - service will populate from DB
        state["db"]
    )
    
    state["answer"] = result["answer"]
    state["citations"] = result["citations"]
    return state


def direct_answer_node(state: AgentState) -> AgentState:
    """Generate answer directly without document search."""
    llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    
    response = llm.invoke(state["query"])
    
    state["answer"] = response.content
    state["citations"] = []
    return state


def create_rag_graph():
    """Create the LangGraph agent."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("guardrails_check", guardrails_check_node)
    workflow.add_node("classify_intent", classify_intent_node)
    workflow.add_node("rewrite_query", rewrite_query_node)
    workflow.add_node("hybrid_retrieve", hybrid_retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("check_sufficiency", check_sufficiency_node)
    workflow.add_node("generate_answer", generate_answer_node)
    workflow.add_node("direct_answer", direct_answer_node)
    
    workflow.set_entry_point("guardrails_check")
    
    workflow.add_conditional_edges(
        "guardrails_check",
        lambda state: "blocked" if not state.get("guardrails_passed", True) else "passed",
        {
            "blocked": END,
            "passed": "classify_intent"
        }
    )
    
    workflow.add_conditional_edges(
        "classify_intent",
        lambda state: state["intent"],
        {
            "document_query": "rewrite_query",
            "chitchat": "direct_answer"
        }
    )
    
    workflow.add_edge("rewrite_query", "hybrid_retrieve")
    workflow.add_edge("hybrid_retrieve", "rerank")
    workflow.add_edge("rerank", "check_sufficiency")
    
    workflow.add_conditional_edges(
        "check_sufficiency",
        lambda state: "sufficient" if state.get("is_sufficient", False) else "insufficient",
        {
            "sufficient": "generate_answer",
            "insufficient": END
        }
    )
    
    workflow.add_edge("generate_answer", END)
    workflow.add_edge("direct_answer", END)
    
    return workflow.compile()


class RAGAgent:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.graph = create_rag_graph()

    async def run(self, query: str, session_id: str = None, document_ids: List[int] = None) -> dict:
        """Run the RAG agent."""
        start_time = time.time()

        initial_state: AgentState = {
            "query": query,
            "session_id": session_id or "",
            "document_ids": document_ids or [],
            "rewritten_queries": [],
            "retrieved_chunks": [],
            "reranked_chunks": [],
            "intent": "",
            "answer": "",
            "citations": [],
            "messages": [],
            "db": self.db,
            "guardrails_passed": True,
            "guardrails_reason": ""
        }

        # Run the graph
        final_state = self.graph.invoke(initial_state)

        end_time = time.time()
        latency_ms = int((end_time - start_time) * 1000)

        # Estimate token count
        token_count = int(len(final_state["answer"].split()) * 1.3) if final_state["answer"] else 0

        # Get was_sufficient from state
        was_sufficient = final_state.get("is_sufficient", None)

        return {
            "answer": final_state["answer"],
            "citations": final_state["citations"],
            "intent": final_state["intent"],
            "chunks_used": len(final_state["reranked_chunks"]),
            "latency_ms": latency_ms,
            "was_sufficient": was_sufficient,
            "token_count": token_count
        }
