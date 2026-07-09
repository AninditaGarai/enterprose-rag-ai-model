from sqlalchemy import Column, Integer, String, DateTime, Enum
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime
import enum


class DocumentStatus(str, enum.Enum):
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    file_path = Column(String, nullable=True)
    url = Column(String, nullable=True)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.PROCESSING)
    upload_time = Column(DateTime, default=datetime.utcnow)
    total_chunks = Column(Integer, default=0)
    
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
