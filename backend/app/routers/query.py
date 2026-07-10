from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional
from app.database import get_db
from app.agent.rag_agent import RAGAgent
from app.services.evaluator import EvaluatorService
from app.models.evaluation import Evaluation
from app.models.chunk import Chunk
from app.models.document import Document
from langchain_groq import ChatGroq
from app.config import settings

router = APIRouter(tags=["query"])


class QueryRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    document_ids: Optional[List[int]] = None


class CompareRequest(BaseModel):
    query: str
    document_ids: List[int]


@router.post("/")
async def query(request: QueryRequest, db: AsyncSession = Depends(get_db)):
    """Main RAG query endpoint."""
    agent = RAGAgent(db)
    result = await agent.run(
        query=request.query,
        session_id=request.session_id,
        document_ids=request.document_ids
    )
    return result


@router.post("/compare")
async def compare_documents(request: CompareRequest, db: AsyncSession = Depends(get_db)):
    """Compare answers across multiple documents."""
    llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    
    results = []
    for doc_id in request.document_ids:
        # Run retrieval for this document
        from app.services.retrieval import RetrievalService
        retrieval_service = RetrievalService()
        chunks = await retrieval_service.hybrid_retrieve(db, request.query, document_ids=[doc_id])
        
        # Get document
        result = await db.execute(select(Document).where(Document.id == doc_id))
        document = result.scalar_one_or_none()
        if not document:
            continue
        
        # Generate answer for this document
        context = "\n\n".join([chunk.content for chunk in chunks])
        
        prompt = f"""Answer the following question based on the provided context.
Be concise and focus on key information.

Question: {request.query}

Context: {context}

Answer:"""
        
        response = llm.invoke(prompt)
        answer = response.content
        
        # Extract key points
        key_points_prompt = f"""Extract 3-5 key points from the following answer.
Return as a JSON list of strings.

Answer: {answer}

Key points:"""
        
        key_points_response = llm.invoke(key_points_prompt)
        
        import json
        try:
            key_points = json.loads(key_points_response.content).get("key_points", [])
        except:
            key_points = []
        
        results.append({
            "doc_id": doc_id,
            "doc_name": document.filename,
            "answer": answer,
            "key_points": key_points
        })
    
    return {"comparisons": results}
