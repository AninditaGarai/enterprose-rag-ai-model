# Enterprise RAG Platform


A production-grade, enterprise-level Retrieval-Augmented Generation (RAG) platform where users can upload documents (PDFs, DOCX, TXT) or provide website URLs, then ask natural language questions and receive accurate, cited answers grounded in their own documents.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────────────┐  │
│  │ Upload   │  │  Chat    │  │      Evaluation Dashboard     │  │
│  │  Page    │  │  Page    │  │                              │  │
│  └──────────┘  └──────────┘  └──────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    LangGraph Agent                        │  │
│  │  classify_intent → rewrite_query → hybrid_retrieve →      │  │
│  │  rerank → check_sufficiency → generate_answer             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Ingestion   │  │  Retrieval   │  │  Reranker    │         │
│  │  Service     │  │  Service     │  │  Service     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│                              │                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Citation    │  │  Memory      │  │  Evaluator   │         │
│  │  Service     │  │  Service     │  │  Service     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ PostgreSQL   │  │    Redis     │  │   Celery     │         │
│  │  + pgvector  │  │  (Memory)    │  │  (Tasks)     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

### Backend
- **Python 3.11+**
- **FastAPI** — REST API framework
- **LangGraph** — agentic orchestration
- **LangChain** — document loaders, text splitters, LLM chains
- **PostgreSQL** — stores users, documents metadata, conversation history
- **pgvector** — stores and queries vector embeddings
- **BM25** — keyword-based sparse retrieval
- **Sentence Transformers (all-MiniLM-L6-v2)** — for generating embeddings locally
- **OpenAI GPT-4o** — the LLM for answer generation
- **CrossEncoder (ms-marco-MiniLM-L-6-v2)** — for reranking retrieved chunks
- **Redis** — conversation memory / session caching
- **Celery + Redis** — background task queue for document ingestion
- **Docker + Docker Compose** — containerize everything

### Frontend
- **React 18 + TypeScript**
- **Vite** — build tool
- **Tailwind CSS** — styling
- **shadcn/ui** — component library
- **React Query (TanStack Query)** — API state management
- **React Router v6** — routing
- **Recharts** — evaluation dashboard charts

## Features

- **Document Ingestion**: Upload PDFs, DOCX, TXT files or ingest from URLs
- **Hybrid Retrieval**: Combines vector search (semantic) with BM25 (keyword) using Reciprocal Rank Fusion
- **Query Rewriting**: LLM-based query expansion for better retrieval
- **Reranking**: CrossEncoder reranking for improved relevance
- **Citations**: Answers include source citations with document name, page number, and snippet
- **Conversation Memory**: Redis-based conversation history with session management
- **Multi-Document Comparison**: Compare answers across multiple documents side-by-side
- **RAG Evaluation**: Faithfulness and context precision metrics with dashboard visualization
- **LangGraph Agent**: Intelligent routing between document search and direct LLM answers

## Setup Instructions

### Prerequisites

- Docker and Docker Compose installed (version 20.10+)
- OpenAI API key
- At least 4GB RAM available for Docker
- 10GB free disk space

### Configuration

1. Clone the repository:
```bash
git clone <repository-url>
cd timepass
```

2. Create environment files:

**Backend (.env):**
```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and add your OpenAI API key:
```
DATABASE_URL=postgresql://raguser:ragpass@postgres:5432/ragdb
REDIS_URL=redis://redis:6379
OPENAI_API_KEY=your-openai-api-key-here
```

**Frontend (.env):**
```bash
cp frontend/.env.example frontend/.env
```

The frontend `.env` should contain:
```
VITE_API_URL=http://localhost:8000
```

### Running with Docker Compose

1. Start all services:
```bash
docker-compose up --build
```

This will start:
- PostgreSQL with pgvector on port 5432
- Redis on port 6379
- Backend API on port 8000
- Celery worker for background tasks
- Frontend on port 3000

2. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Database Initialization

The database is automatically initialized on startup with the pgvector extension. Tables are created via SQLAlchemy.

### Running Database Migrations (Optional)

If you need to run Alembic migrations manually:

```bash
docker-compose exec backend alembic upgrade head
```

## Usage

### 1. Upload Documents

Navigate to the Upload page and:
- Drag and drop PDF, DOCX, or TXT files
- Or provide a URL to ingest web content

Documents are processed in the background by Celery workers.

### 2. Chat with Documents

Navigate to the Chat page:
- Select documents to search from the sidebar
- Ask natural language questions
- Receive answers with citations
- Toggle "Compare documents" to compare answers across multiple documents

### 3. View Evaluation Metrics

Navigate to the Evaluation Dashboard:
- View faithfulness and context precision metrics over time
- See aggregate statistics
- Review evaluation history

## API Endpoints

### Documents
- `POST /documents/upload` — Upload a file
- `POST /documents/url` — Ingest from URL
- `GET /documents` — List all documents
- `DELETE /documents/{id}` — Delete a document

### Query
- `POST /query` — Main RAG query endpoint
- `POST /query/compare` — Multi-document comparison

### Conversations
- `GET /conversations/{session_id}` — Get conversation history
- `DELETE /conversations/{session_id}` — Clear conversation

### Evaluation
- `GET /evaluation/metrics` — Get aggregate metrics
- `POST /evaluation/run` — Run evaluation on query-answer pair
- `GET /evaluation/history` — Get evaluation history

## Project Structure

```
enterprise-rag/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app entrypoint
│   │   ├── config.py                # Settings via pydantic-settings
│   │   ├── database.py              # SQLAlchemy + pgvector setup
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   │   ├── document.py
│   │   │   ├── chunk.py
│   │   │   ├── conversation.py
│   │   │   └── evaluation.py
│   │   ├── routers/                 # FastAPI route handlers
│   │   │   ├── documents.py
│   │   │   ├── query.py
│   │   │   ├── conversations.py
│   │   │   └── evaluation.py
│   │   ├── services/
│   │   │   ├── ingestion.py         # Document loading, chunking, embedding
│   │   │   ├── retrieval.py         # Hybrid search (BM25 + vector)
│   │   │   ├── reranker.py          # CrossEncoder reranking
│   │   │   ├── query_rewriter.py    # LLM-based query expansion
│   │   │   ├── citation.py          # Citation generation
│   │   │   ├── memory.py            # Redis conversation memory
│   │   │   └── evaluator.py         # RAG metrics computation
│   │   ├── agent/
│   │   │   └── rag_agent.py         # LangGraph agent graph
│   │   └── tasks/
│   │       └── celery_tasks.py      # Background ingestion jobs
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── ui/                  # shadcn/ui components
│   │   ├── pages/
│   │   │   ├── Upload.tsx
│   │   │   ├── Chat.tsx
│   │   │   └── Evaluation.tsx
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── lib/
│   │   │   └── utils.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── Dockerfile
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

## Development

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

## Troubleshooting

### Documents not processing
- Check Celery worker logs: `docker-compose logs celery_worker`
- Ensure Redis is running: `docker-compose logs redis`

### Database connection errors
- Ensure PostgreSQL is healthy: `docker-compose ps postgres`
- Check database URL in `.env` file

### Frontend API errors
- Verify `VITE_API_URL` in frontend `.env`
- Check backend is running: `docker-compose logs backend`

## License

MIT License
#   e n t e r p r o s e - r a g - a i - m o d e l  
    
 