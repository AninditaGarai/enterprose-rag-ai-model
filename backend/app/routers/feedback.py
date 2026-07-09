from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ..database import get_db
from ..models.feedback import Feedback
from ..models.user import User, UserRole
from ..core.auth import get_current_user, require_role
from datetime import datetime

router = APIRouter(prefix="/feedback", tags=["feedback"])


class FeedbackRequest(BaseModel):
    session_id: str
    question: str
    answer: str
    retrieved_chunks: Optional[List[dict]] = None
    rating: int  # 1 for thumbs up, -1 for thumbs down


class FeedbackResponse(BaseModel):
    id: int
    session_id: str
    question: str
    generated_answer: str
    rating: int
    created_at: datetime
    user_id: Optional[str]


@router.post("/", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Submit feedback for a query-answer pair."""
    if request.rating not in [1, -1]:
        raise HTTPException(status_code=400, detail="Rating must be 1 (thumbs up) or -1 (thumbs down)")
    
    feedback = Feedback(
        session_id=request.session_id,
        question=request.question,
        retrieved_chunks=request.retrieved_chunks,
        generated_answer=request.answer,
        rating=request.rating,
        user_id=current_user.id
    )
    
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    
    return feedback


@router.get("/", response_model=List[FeedbackResponse])
async def get_all_feedback(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get all feedback (admin only)."""
    feedback = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    return feedback
