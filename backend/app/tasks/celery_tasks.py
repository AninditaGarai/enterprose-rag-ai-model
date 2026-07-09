from app.tasks.celery_app import celery_app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.services.ingestion import IngestionService
from app.models.document import Document, DocumentStatus
import logging

logger = logging.getLogger(__name__)

# Use sync engine for Celery tasks
sync_engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
SyncSession = sessionmaker(bind=sync_engine)


@celery_app.task(bind=True, max_retries=3)
def ingest_file_task(self, file_path: str, filename: str, file_type: str, document_id: int):
    """Background task to ingest a file."""
    db: Session = SyncSession()
    try:
        # Get document record
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(f"Document {document_id} not found")
            return {"status": "error", "message": "Document not found"}

        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        db.commit()

        # Perform ingestion using sync-compatible approach
        ingestion_service = IngestionService()

        # Load document
        texts = ingestion_service.load_document(file_path, file_type)

        # Chunk text
        chunks = ingestion_service.chunk_text(texts)

        # Generate embeddings
        embeddings = ingestion_service.generate_embeddings(chunks)

        # Store chunks
        from app.models.chunk import Chunk
        for idx, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            chunk = Chunk(
                document_id=document.id,
                content=chunk_text,
                embedding=embedding,
                chunk_index=idx
            )
            db.add(chunk)

        # Update document status
        document.status = DocumentStatus.READY
        document.total_chunks = len(chunks)
        db.commit()

        logger.info(f"Successfully ingested file {filename} (document_id={document_id})")
        return {"status": "success", "document_id": document_id, "chunks": len(chunks)}

    except Exception as exc:
        logger.error(f"Error ingesting file {filename}: {exc}")
        # Update document status to failed
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.status = DocumentStatus.FAILED
                db.commit()
        except:
            pass
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=5 * (self.request.retries + 1))
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def ingest_url_task(self, url: str, filename: str, document_id: int):
    """Background task to ingest a URL."""
    db: Session = SyncSession()
    try:
        # Get document record
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(f"Document {document_id} not found")
            return {"status": "error", "message": "Document not found"}

        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        db.commit()

        # Perform ingestion using sync-compatible approach
        ingestion_service = IngestionService()

        # Load URL
        texts = ingestion_service.load_url(url)

        # Chunk text
        chunks = ingestion_service.chunk_text(texts)

        # Generate embeddings
        embeddings = ingestion_service.generate_embeddings(chunks)

        # Store chunks
        from app.models.chunk import Chunk
        for idx, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            chunk = Chunk(
                document_id=document.id,
                content=chunk_text,
                embedding=embedding,
                chunk_index=idx
            )
            db.add(chunk)

        # Update document status
        document.status = DocumentStatus.READY
        document.total_chunks = len(chunks)
        db.commit()

        logger.info(f"Successfully ingested URL {url} (document_id={document_id})")
        return {"status": "success", "document_id": document_id, "chunks": len(chunks)}

    except Exception as exc:
        logger.error(f"Error ingesting URL {url}: {exc}")
        # Update document status to failed
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.status = DocumentStatus.FAILED
                db.commit()
        except:
            pass
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=5 * (self.request.retries + 1))
    finally:
        db.close()
