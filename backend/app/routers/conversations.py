from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.memory import MemoryService

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/{session_id}")
async def get_conversation(session_id: str):
    """Get conversation history for a session."""
    memory_service = MemoryService()
    messages = memory_service.get_conversation(session_id)
    return {"messages": messages}


@router.delete("/{session_id}")
async def delete_conversation(session_id: str):
    """Delete conversation history for a session."""
    memory_service = MemoryService()
    memory_service.clear_conversation(session_id)
    return {"message": "Conversation deleted"}
