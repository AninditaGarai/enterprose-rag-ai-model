from sentence_transformers import CrossEncoder
from typing import List
from ..models.chunk import Chunk
from ..config import settings


class RerankerService:
    def __init__(self):
        self.reranker = CrossEncoder(settings.RERANKER_MODEL)
    
    def rerank(self, query: str, chunks: List[Chunk], top_k: int = 5) -> List[Chunk]:
        """Rerank chunks using CrossEncoder."""
        if not chunks:
            return []
        
        # Prepare query-chunk pairs
        pairs = [(query, chunk.content) for chunk in chunks]
        
        # Score pairs
        scores = self.reranker.predict(pairs)
        
        # Sort chunks by score
        scored_chunks = list(zip(chunks, scores))
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        
        # Return top-k chunks
        reranked_chunks = [chunk for chunk, score in scored_chunks[:top_k]]
        
        return reranked_chunks
