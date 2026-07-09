from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://raguser:ragpass@postgres:5432/ragdb"
    REDIS_URL: str = "redis://redis:6379"
    GROQ_API_KEY: str = ""
    UPLOAD_DIR: str = "/app/uploads"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    MAX_CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64
    TOP_K_RETRIEVAL: int = 20
    TOP_K_RERANK: int = 5
    MAX_CONVERSATION_TURNS: int = 10

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
