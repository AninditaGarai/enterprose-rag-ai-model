from langchain_groq import ChatGroq
from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.chunk import Chunk
from app.models.document import Document
from app.config import settings


class CitationService:
    def __init__(self):
        self.llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)

    def generate_answer_with_citations(
        self,
        query: str,
        chunks: List[Chunk],
        documents: Dict[int, Document],
        db: AsyncSession = None
    ) -> Dict:
        """Generate answer with citations from chunks."""
        # Populate document_dict from DB if not provided
        if not documents and db:
            result = db.execute(select(Document))
            all_docs = result.scalars().all()
            documents = {doc.id: doc for doc in all_docs}

        # Prepare context
        context = ""
        for idx, chunk in enumerate(chunks):
            doc = documents.get(chunk.document_id)
            doc_name = doc.filename if doc else "Unknown"
            context += f"[{idx+1}] {doc_name} (Page {chunk.page_number or 'N/A'}): {chunk.content}\n\n"
        
        prompt = f"""You are a helpful assistant that answers questions based on the provided context.
Your answer must:
1. Be accurate and based only on the provided context
2. Mark every factual claim with citation superscripts like [1], [2], etc.
3. Return your answer in the following JSON format:
{{
  "answer": "Your answer with citations like [1], [2]",
  "citations": [
    {{"id": 1, "doc": "document_name", "page": 4, "snippet": "relevant text snippet"}},
    {{"id": 2, "doc": "document_name", "page": 5, "snippet": "relevant text snippet"}}
  ]
}}

IMPORTANT: If the provided context does not contain enough information to answer the question,
respond with exactly: "I don't have enough information in the provided documents to answer this question."
Do not make up an answer. Do not use outside knowledge.

Context:
{context}

Question: {query}

JSON response:"""
        
        response = self.llm.invoke(prompt)

        import json
        try:
            result = json.loads(response.content)
        except json.JSONDecodeError as e:
            # Fallback if LLM returns malformed JSON
            return {
                "answer": response.content,
                "citations": [],
                "error": f"Failed to parse LLM response as JSON: {e}"
            }

        return result
