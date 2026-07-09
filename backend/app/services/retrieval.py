from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from app.models.chunk import Chunk
from app.models.document import Document
from app.config import settings


class RetrievalService:
    def __init__(self):
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
    
    async def vector_search(
        self,
        db: AsyncSession,
        query_embedding: List[float],
        document_ids: Optional[List[int]] = None,
        top_k: int = 20
    ) -> List[tuple]:
        """Perform vector similarity search using pgvector."""
        from pgvector.sqlalchemy import Vector
        
        query = select(
            Chunk.id,
            Chunk.content,
            Chunk.document_id,
            Chunk.page_number,
            func.cosine_distance(Chunk.embedding, query_embedding).label('distance')
        )
        
        if document_ids:
            query = query.where(Chunk.document_id.in_(document_ids))
        
        query = query.order_by('distance').limit(top_k)
        
        result = await db.execute(query)
        results = result.all()
        
        # Convert to list of tuples (chunk_id, score)
        ranked_results = []
        for idx, (chunk_id, chunk_text, doc_id, page_num, distance) in enumerate(results):
            ranked_results.append((chunk_id, 1 - distance))  # Convert distance to similarity
        
        return ranked_results
    
    async def bm25_search(
        self,
        db: AsyncSession,
        query: str,
        document_ids: Optional[List[int]] = None,
        top_k: int = 20
    ) -> List[tuple]:
        """Perform BM25 keyword search."""
        # Get all chunks
        chunks_query = select(Chunk.id, Chunk.content, Chunk.document_id, Chunk.page_number)
        
        if document_ids:
            chunks_query = chunks_query.where(Chunk.document_id.in_(document_ids))
        
        result = await db.execute(chunks_query)
        chunks = result.all()
        
        if not chunks:
            return []
        
        # Tokenize chunks
        corpus = [chunk.content.lower().split() for _, chunk_text, _, _ in chunks]
        
        # Build BM25 index
        bm25 = BM25Okapi(corpus)
        
        # Tokenize query
        tokenized_query = query.lower().split()
        
        # Get scores
        doc_scores = bm25.get_scores(tokenized_query)
        
        # Rank results
        ranked_indices = sorted(range(len(doc_scores)), key=lambda i: doc_scores[i], reverse=True)
        
        # Return top-k results
        ranked_results = []
        for idx in ranked_indices[:top_k]:
            chunk_id, chunk_text, doc_id, page_num = chunks[idx]
            ranked_results.append((chunk_id, doc_scores[idx]))
        
        return ranked_results
    
    def reciprocal_rank_fusion(
        self,
        vector_results: List[tuple],
        bm25_results: List[tuple],
        k: int = 60
    ) -> List[tuple]:
        """Fuse results using Reciprocal Rank Fusion."""
        fused_scores = {}
        
        # Process vector results
        for rank, (chunk_id, score) in enumerate(vector_results):
            if chunk_id not in fused_scores:
                fused_scores[chunk_id] = 0
            fused_scores[chunk_id] += 1 / (k + rank + 1)
        
        # Process BM25 results
        for rank, (chunk_id, score) in enumerate(bm25_results):
            if chunk_id not in fused_scores:
                fused_scores[chunk_id] = 0
            fused_scores[chunk_id] += 1 / (k + rank + 1)
        
        # Sort by fused score
        ranked_results = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)
        
        return ranked_results
    
    async def hybrid_retrieve(
        self,
        db: AsyncSession,
        query: str,
        document_ids: Optional[List[int]] = None
    ) -> List[Chunk]:
        """Perform hybrid retrieval (vector + BM25 with RRF)."""
        # Generate query embedding
        query_embedding = self.embedding_model.encode(query, convert_to_numpy=True).tolist()
        
        # Vector search
        vector_results = await self.vector_search(
            db,
            query_embedding,
            document_ids=document_ids,
            top_k=settings.TOP_K_RETRIEVAL
        )
        
        # BM25 search
        bm25_results = await self.bm25_search(
            db,
            query,
            document_ids=document_ids,
            top_k=settings.TOP_K_RETRIEVAL
        )
        
        # Fuse results
        fused_results = self.reciprocal_rank_fusion(
            vector_results,
            bm25_results,
            k=60
        )
        
        # Get top-k chunks
        top_chunk_ids = [chunk_id for chunk_id, _ in fused_results[:settings.TOP_K_RERANK]]
        
        # Fetch chunks from database
        chunks_query = select(Chunk).where(Chunk.id.in_(top_chunk_ids))
        result = await db.execute(chunks_query)
        chunks = result.scalars().all()
        
        # Sort chunks according to fused ranking
        chunk_dict = {chunk.id: chunk for chunk in chunks}
        sorted_chunks = []
        for chunk_id in top_chunk_ids:
            if chunk_id in chunk_dict:
                sorted_chunks.append(chunk_dict[chunk_id])
        
        return sorted_chunks
