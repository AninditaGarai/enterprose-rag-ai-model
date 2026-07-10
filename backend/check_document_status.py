import asyncio
from app.database import AsyncSessionLocal
from app.models.document import Document
from app.models.chunk import Chunk
from sqlalchemy import select

async def check_document_status():
    async with AsyncSessionLocal() as session:
        # Check document status
        result = await session.execute(select(Document))
        documents = result.scalars().all()
        print(f"Documents in database: {len(documents)}")
        for doc in documents:
            print(f"  - ID: {doc.id}")
            print(f"    Filename: {doc.filename}")
            print(f"    Status: {doc.status.value}")
            print(f"    File Type: {doc.file_type}")
            print(f"    Total Chunks: {doc.total_chunks}")
            print(f"    Upload Time: {doc.upload_time}")
        
        # Check chunks
        result = await session.execute(select(Chunk))
        chunks = result.scalars().all()
        print(f"\nChunks in database: {len(chunks)}")
        for chunk in chunks:
            print(f"  - ID: {chunk.id}")
            print(f"    Document ID: {chunk.document_id}")
            print(f"    Content: {chunk.content[:100]}...")
            print(f"    Embedding: {'Present' if chunk.embedding is not None else 'Missing'}")

if __name__ == "__main__":
    asyncio.run(check_document_status())
