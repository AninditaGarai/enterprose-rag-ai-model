import asyncio
import asyncpg
import os
import logging

logger = logging.getLogger(__name__)

async def init_db():
    """Initialize database with pgvector extension."""
    db_url = os.getenv("DATABASE_URL", "postgresql://raguser:ragpass@postgres:5432/ragdb")
    
    # Parse connection params
    db_url_clean = db_url.replace("postgresql://", "").replace("postgres://", "")
    user_pass, host_db = db_url_clean.split("@")
    user, password = user_pass.split(":")
    host_port, database = host_db.split("/")
    if ":" in host_port:
        host, port = host_port.split(":")
    else:
        host, port = host_port, "5432"
    
    # Retry connection with backoff
    for attempt in range(10):
        try:
            conn = await asyncpg.connect(
                host=host, port=int(port),
                user=user, password=password, database=database
            )
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            await conn.close()
            logger.info("pgvector extension enabled successfully")
            return True
        except Exception as e:
            logger.warning(f"DB connection attempt {attempt+1}/10 failed: {e}")
            await asyncio.sleep(3)
    
    raise Exception("Could not connect to database after 10 attempts")

if __name__ == "__main__":
    asyncio.run(init_db())
