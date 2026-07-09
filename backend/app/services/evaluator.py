from langchain_groq import ChatGroq
from typing import List, Dict
from app.models.chunk import Chunk
from app.config import settings


class EvaluatorService:
    def __init__(self):
        self.llm = ChatGroq(model="llama3-70b-8192", api_key=settings.GROQ_API_KEY)
    
    def evaluate_faithfulness(self, context: str, answer: str) -> float:
        """Evaluate faithfulness: does the answer only use information from context?"""
        prompt = f"""Given the context and answer, identify claims in the answer.
For each claim, check if it's supported by the context.
Return a faithfulness score between 0 and 1, where 1 means all claims are supported.

Context: {context}

Answer: {answer}

Return only the score as a number between 0 and 1:"""
        
        response = self.llm.invoke(prompt)
        
        try:
            score = float(response.content.strip())
            return min(max(score, 0.0), 1.0)
        except:
            return 0.5
    
    def evaluate_context_precision(self, question: str, chunks: List[Chunk]) -> float:
        """Evaluate context precision: are the retrieved chunks relevant to the question?"""
        if not chunks:
            return 0.0
        
        scores = []
        for chunk in chunks:
            prompt = f"""Given the question and context chunk, rate the relevance on a scale of 0 to 1.
Return only the score as a number between 0 and 1.

Question: {question}

Context chunk: {chunk.content}

Relevance score:"""
            
            response = self.llm.invoke(prompt)
            
            try:
                score = float(response.content.strip())
                scores.append(min(max(score, 0.0), 1.0))
            except:
                scores.append(0.5)
        
        # Return average score
        return sum(scores) / len(scores)
    
    def evaluate_context_recall(self, question: str, context_chunks: List[Chunk], answer: str) -> float:
        """Evaluate context recall: what fraction of needed information is present in context?"""
        context = "\n\n".join([chunk.content for chunk in context_chunks])
        
        prompt = f"""Given the question and the retrieved context, what fraction of the information needed to answer the question is present in the context?
Consider what information would be required to fully answer the question, and check how much of that is available in the context.
Return a score from 0.0 to 1.0, where 1.0 means all necessary information is present.

Question: {question}

Context: {context[:3000]}

Answer: {answer[:1000]}

Return only the score as a number between 0 and 1:"""
        
        response = self.llm.invoke(prompt)
        
        try:
            score = float(response.content.strip())
            return min(max(score, 0.0), 1.0)
        except:
            return 0.5
    
    def evaluate_answer_relevancy(self, question: str, answer: str) -> float:
        """Evaluate answer relevancy: how relevant is the answer to the question?"""
        prompt = f"""Given the question and the answer, rate how relevant the answer is to the question.
Consider if the answer directly addresses the question, provides useful information, and avoids irrelevant content.
Return a score from 0.0 to 1.0, where 1.0 means perfectly relevant.

Question: {question}

Answer: {answer[:1000]}

Return only the score as a number between 0 and 1:"""
        
        response = self.llm.invoke(prompt)
        
        try:
            score = float(response.content.strip())
            return min(max(score, 0.0), 1.0)
        except:
            return 0.5
    
    def evaluate(
        self,
        query: str,
        answer: str,
        chunks: List[Chunk]
    ) -> Dict[str, float]:
        """Run full evaluation on query-answer pair."""
        # Prepare context
        context = "\n\n".join([chunk.content for chunk in chunks])
        
        # Evaluate faithfulness
        faithfulness = self.evaluate_faithfulness(context, answer)
        
        # Evaluate context precision
        context_precision = self.evaluate_context_precision(query, chunks)
        
        # Evaluate context recall
        context_recall = self.evaluate_context_recall(query, chunks, answer)
        
        # Evaluate answer relevancy
        answer_relevancy = self.evaluate_answer_relevancy(query, answer)
        
        return {
            "faithfulness": faithfulness,
            "context_precision": context_precision,
            "context_recall": context_recall,
            "answer_relevancy": answer_relevancy
        }
