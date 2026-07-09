from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import engine, Base
from app.routers import documents, query, conversations, evaluation, auth, feedback, admin
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create all tables on startup
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Database init error: {e}")
    yield
    await engine.dispose()

app = FastAPI(
    title="Enterprise RAG Platform",
    description="Production-grade RAG with hybrid retrieval",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, tags=["auth"])
app.include_router(documents.router, prefix="/documents", tags=["documents"])
app.include_router(query.router, prefix="/query", tags=["query"])
app.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
app.include_router(evaluation.router, prefix="/evaluation", tags=["evaluation"])
app.include_router(feedback.router, tags=["feedback"])
app.include_router(admin.router, tags=["admin"])

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Enterprise RAG Platform is running"}

@app.get("/")
async def root():
    return {"message": "Enterprise RAG Platform API", "docs": "/docs"}
