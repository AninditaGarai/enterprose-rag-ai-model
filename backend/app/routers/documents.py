from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from ..database import get_db
from ..models.document import Document
from ..models.user import User, UserRole
from ..services.ingestion import IngestionService
from ..tasks.celery_tasks import ingest_file_task, ingest_url_task
from ..core.auth import get_current_user, require_any_role
import os
import uuid

router = APIRouter(tags=["documents"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any_role(UserRole.ADMIN, UserRole.EMPLOYEE))
):
    """Upload a document (PDF, DOCX, TXT, PPTX, MD, CSV, XLSX, HTML)."""
    # Determine file type
    file_extension = file.filename.split(".")[-1].lower()
    if file_extension not in ["pdf", "docx", "txt", "pptx", "md", "csv", "xlsx", "html"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    # Save file
    file_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{file.filename}")
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Create document record
    document = Document(
        filename=file.filename,
        file_type=file_extension,
        file_path=file_path,
        status="processing"
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    # Trigger background ingestion
    ingest_file_task.delay(file_path, file.filename, file_extension, document.id)
    
    return {"document_id": document.id, "status": "processing"}


@router.post("/url")
async def ingest_url(url: str, filename: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_any_role(UserRole.ADMIN, UserRole.EMPLOYEE))):
    """Ingest a document from URL."""
    # Create document record
    document = Document(
        filename=filename,
        file_type="url",
        url=url,
        status="processing"
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    # Trigger background ingestion
    ingest_url_task.delay(url, filename, document.id)
    
    return {"document_id": document.id, "status": "processing"}


@router.get("/")
async def list_documents(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """List all documents."""
    result = await db.execute(select(Document))
    documents = result.scalars().all()
    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "status": doc.status.value,
            "upload_time": doc.upload_time,
            "total_chunks": doc.total_chunks
        }
        for doc in documents
    ]


@router.delete("/{document_id}")
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_any_role(UserRole.ADMIN, UserRole.EMPLOYEE))):
    """Delete a document and its chunks."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete associated chunks
    from ..models.chunk import Chunk
    await db.execute(select(Chunk).where(Chunk.document_id == document_id))
    chunks_result = await db.execute(select(Chunk).where(Chunk.document_id == document_id))
    chunks = chunks_result.scalars().all()
    for chunk in chunks:
        await db.delete(chunk)
    
    # Delete document
    await db.delete(document)
    await db.commit()
    
    # Delete file if exists
    if document.file_path and os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    return {"message": "Document deleted successfully"}
