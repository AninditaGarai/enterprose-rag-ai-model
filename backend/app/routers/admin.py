from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ..database import get_db
from ..models.user import User, UserRole
from ..models.document import Document
from ..models.evaluation import Evaluation
from ..models.feedback import Feedback
from ..core.auth import get_current_user, require_role
from sqlalchemy import select, func, cast, Date
from datetime import datetime, timedelta, date

router = APIRouter(prefix="/admin", tags=["admin"])


class UserStats(BaseModel):
    total_users: int
    active_users: int
    users_by_role: dict


class DocumentStats(BaseModel):
    total_documents: int
    documents_by_status: dict
    total_chunks: int


class SystemStats(BaseModel):
    user_stats: UserStats
    document_stats: DocumentStats
    total_evaluations: int
    total_feedback: int


@router.get("/stats", response_model=SystemStats)
async def get_system_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get system statistics (admin only)."""
    # User stats
    total_users = db.query(func.count(User.id)).scalar()
    active_users = db.query(func.count(User.id)).filter(User.is_active == True).scalar()
    
    users_by_role = {}
    for role in UserRole:
        count = db.query(func.count(User.id)).filter(User.role == role).scalar()
        users_by_role[role.value] = count
    
    user_stats = UserStats(
        total_users=total_users,
        active_users=active_users,
        users_by_role=users_by_role
    )
    
    # Document stats
    total_documents = db.query(func.count(Document.id)).scalar()
    
    documents_by_status = {}
    for status in ["ready", "processing", "failed"]:
        count = db.query(func.count(Document.id)).filter(Document.status == status).scalar()
        documents_by_status[status] = count
    
    total_chunks = db.query(func.count(func.distinct(Chunk.id))).scalar() if hasattr(db.query, 'scalar') else 0
    
    document_stats = DocumentStats(
        total_documents=total_documents,
        documents_by_status=documents_by_status,
        total_chunks=total_chunks
    )
    
    # Other stats
    total_evaluations = db.query(func.count(Evaluation.id)).scalar()
    total_feedback = db.query(func.count(Feedback.id)).scalar()
    
    return SystemStats(
        user_stats=user_stats,
        document_stats=document_stats,
        total_evaluations=total_evaluations,
        total_feedback=total_feedback
    )


class UserListResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


@router.get("/users", response_model=List[UserListResponse])
async def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """List all users (admin only)."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return users


class UserUpdate(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


@router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Update user role or active status (admin only)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if update.role is not None:
        user.role = update.role
    if update.is_active is not None:
        user.is_active = update.is_active
    
    db.commit()
    return {"message": "User updated successfully"}


class DocumentListResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    upload_time: datetime
    total_chunks: int


class TokenUsageResponse(BaseModel):
    date: str
    tokens: int


class PopularQuestionResponse(BaseModel):
    question: str
    count: int


class FailedQueryResponse(BaseModel):
    question: str
    created_at: datetime
    latency_ms: Optional[int] = None


class LatencyResponse(BaseModel):
    date: str
    avg_latency_ms: float


@router.get("/documents", response_model=List[DocumentListResponse])
async def list_all_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """List all documents (admin only)."""
    documents = db.query(Document).order_by(Document.upload_time.desc()).all()
    return documents


@router.delete("/documents/{document_id}")
async def delete_document_admin(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Delete any document (admin only)."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    db.delete(document)
    db.commit()
    return {"message": "Document deleted successfully"}


@router.get("/analytics/token-usage", response_model=List[TokenUsageResponse])
async def get_token_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get daily token usage for last 30 days (admin only)."""
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    results = db.query(
        cast(Evaluation.timestamp, Date).label('date'),
        func.coalesce(func.sum(Evaluation.token_count), 0).label('tokens')
    ).filter(
        Evaluation.timestamp >= thirty_days_ago
    ).group_by(
        cast(Evaluation.timestamp, Date)
    ).order_by(
        cast(Evaluation.timestamp, Date)
    ).all()
    
    return [
        TokenUsageResponse(date=str(row.date), tokens=row.tokens or 0)
        for row in results
    ]


@router.get("/analytics/popular-questions", response_model=List[PopularQuestionResponse])
async def get_popular_questions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get top 10 most asked questions (admin only)."""
    results = db.query(
        Evaluation.query,
        func.count(Evaluation.id).label('count')
    ).group_by(
        Evaluation.query
    ).order_by(
        func.count(Evaluation.id).desc()
    ).limit(10).all()
    
    return [
        PopularQuestionResponse(question=row.query, count=row.count)
        for row in results
    ]


@router.get("/analytics/failed-queries", response_model=List[FailedQueryResponse])
async def get_failed_queries(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get recent failed queries where was_sufficient = False (admin only)."""
    results = db.query(Evaluation).filter(
        Evaluation.was_sufficient == False
    ).order_by(
        Evaluation.timestamp.desc()
    ).limit(50).all()
    
    return [
        FailedQueryResponse(
            question=row.query,
            created_at=row.timestamp,
            latency_ms=row.latency_ms
        )
        for row in results
    ]


@router.get("/analytics/latency", response_model=List[LatencyResponse])
async def get_latency(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Get average response latency by date for last 30 days (admin only)."""
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    results = db.query(
        cast(Evaluation.timestamp, Date).label('date'),
        func.avg(Evaluation.latency_ms).label('avg_latency_ms')
    ).filter(
        Evaluation.timestamp >= thirty_days_ago,
        Evaluation.latency_ms.isnot(None)
    ).group_by(
        cast(Evaluation.timestamp, Date)
    ).order_by(
        cast(Evaluation.timestamp, Date)
    ).all()
    
    return [
        LatencyResponse(date=str(row.date), avg_latency_ms=row.avg_latency_ms or 0)
        for row in results
    ]
