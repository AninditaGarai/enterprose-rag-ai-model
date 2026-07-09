from langchain_groq import ChatGroq
from typing import List
from app.config import settings


class QueryRewriter:
    def __init__(self):
        self.llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    
    def rewrite_query(self, query: str) -> List[str]:
        """Generate alternative phrasings of the query for better retrieval."""
        prompt = f"""Given this question, generate 3 alternative phrasings that capture the same intent for better retrieval.
Return only the alternative phrasings, one per line, without numbering.

Original question: {query}

Alternative phrasings:"""
        
        response = self.llm.invoke(prompt)
        
        rewritten_queries = response.content.strip().split('\n')
        
        # Clean up the queries
        cleaned_queries = [q.strip() for q in rewritten_queries if q.strip()]
        
        # Include original query
        all_queries = [query] + cleaned_queries
        
        return all_queries
