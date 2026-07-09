from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ..database import get_db
from ..services.evaluator import EvaluatorService
from ..models.evaluation import Evaluation
from ..models.chunk import Chunk
from ..models.user import User
from ..core.auth import get_current_user
from datetime import datetime

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


class EvaluationRequest(BaseModel):
    query: str
    answer: str
    chunk_ids: List[int]
    latency_ms: Optional[int] = None
    was_sufficient: Optional[bool] = None
    token_count: Optional[int] = None


@router.post("/run")
async def run_evaluation(request: EvaluationRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Run evaluation on a query-answer pair."""
    evaluator = EvaluatorService()

    # Get chunks
    chunks = db.query(Chunk).filter(Chunk.id.in_(request.chunk_ids)).all()

    # Run evaluation
    scores = evaluator.evaluate(request.query, request.answer, chunks)

    # Estimate token count if not provided
    token_count = request.token_count
    if token_count is None:
        token_count = int(len(request.answer.split()) * 1.3)

    # Store evaluation result
    evaluation = Evaluation(
        query=request.query,
        answer=request.answer,
        faithfulness=scores["faithfulness"],
        context_precision=scores["context_precision"],
        context_recall=scores.get("context_recall"),
        answer_relevancy=scores.get("answer_relevancy"),
        latency_ms=request.latency_ms,
        was_sufficient=request.was_sufficient,
        token_count=token_count
    )
    db.add(evaluation)
    db.commit()

    return scores


@router.get("/metrics")
async def get_metrics(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get aggregate evaluation metrics over time."""
    evaluations = db.query(Evaluation).order_by(Evaluation.timestamp).all()
    
    metrics = [
        {
            "timestamp": eval.timestamp,
            "faithfulness": eval.faithfulness,
            "context_precision": eval.context_precision
        }
        for eval in evaluations
    ]
    
    return {"metrics": metrics}


@router.get("/history")
async def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get past evaluation results."""
    evaluations = db.query(Evaluation).order_by(Evaluation.timestamp.desc()).limit(50).all()
    
    return [
        {
            "id": eval.id,
            "query": eval.query,
            "answer": eval.answer[:200] + "..." if len(eval.answer) > 200 else eval.answer,
            "faithfulness": eval.faithfulness,
            "context_precision": eval.context_precision,
            "timestamp": eval.timestamp
        }
        for eval in evaluations
    ]
