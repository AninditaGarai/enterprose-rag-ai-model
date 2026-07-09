from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, WebBaseLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from typing import List, Optional
import os
import pandas as pd
from pptx import Presentation
from openpyxl import load_workbook
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.config import settings


class IngestionService:
    def __init__(self):
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.MAX_CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
    
    def load_document(self, file_path: str, file_type: str) -> List[str]:
        """Load document based on file type."""
        if file_type == "pdf":
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            return [doc.page_content for doc in documents]
        elif file_type == "docx":
            loader = Docx2txtLoader(file_path)
            documents = loader.load()
            return [doc.page_content for doc in documents]
        elif file_type == "txt":
            with open(file_path, 'r', encoding='utf-8') as f:
                return [f.read()]
        elif file_type == "md":
            with open(file_path, 'r', encoding='utf-8') as f:
                return [f.read()]
        elif file_type == "pptx":
            return self._load_pptx(file_path)
        elif file_type == "csv":
            return self._load_csv(file_path)
        elif file_type == "xlsx":
            return self._load_excel(file_path)
        elif file_type == "html":
            return self._load_html(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _load_pptx(self, file_path: str) -> List[str]:
        """Load text from PowerPoint presentation."""
        prs = Presentation(file_path)
        texts = []
        for slide in prs.slides:
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    slide_text.append(shape.text)
            if slide_text:
                texts.append("\n".join(slide_text))
        return texts
    
    def _load_csv(self, file_path: str) -> List[str]:
        """Load text from CSV file."""
        df = pd.read_csv(file_path)
        texts = []
        # Convert rows to text chunks (10 rows per chunk)
        chunk_size = 10
        for i in range(0, len(df), chunk_size):
            chunk = df.iloc[i:i + chunk_size]
            texts.append(chunk.to_string(index=False))
        return texts
    
    def _load_excel(self, file_path: str) -> List[str]:
        """Load text from Excel file."""
        wb = load_workbook(file_path)
        texts = []
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            sheet_data = []
            for row in sheet.iter_rows(values_only=True):
                row_text = "\t".join(str(cell) if cell is not None else "" for cell in row)
                sheet_data.append(row_text)
            if sheet_data:
                texts.append(f"Sheet: {sheet_name}\n" + "\n".join(sheet_data))
        return texts
    
    def _load_html(self, file_path: str) -> List[str]:
        """Load text from HTML file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        soup = BeautifulSoup(html_content, 'html.parser')
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator="\n", strip=True)
        return [text]
    
    def load_url(self, url: str) -> List[str]:
        """Load document from URL."""
        loader = WebBaseLoader(url)
        documents = loader.load()
        return [doc.page_content for doc in documents]
    
    def chunk_text(self, texts: List[str]) -> List[str]:
        """Split text into chunks."""
        all_chunks = []
        for text in texts:
            chunks = self.text_splitter.split_text(text)
            all_chunks.extend(chunks)
        return all_chunks
    
    def generate_embeddings(self, chunks: List[str]) -> List[List[float]]:
        """Generate embeddings for chunks."""
        embeddings = self.embedding_model.encode(chunks, convert_to_numpy=True)
        return embeddings.tolist()
    
    async def ingest_file(
        self,
        db: AsyncSession,
        file_path: str,
        filename: str,
        file_type: str
    ) -> Document:
        """Ingest a file into the database."""
        # Create document record
        document = Document(
            filename=filename,
            file_type=file_type,
            file_path=file_path,
            status=DocumentStatus.PROCESSING
        )
        db.add(document)
        await db.commit()
        await db.refresh(document)
        
        try:
            # Load document
            texts = self.load_document(file_path, file_type)
            
            # Chunk text
            chunks = self.chunk_text(texts)
            
            # Generate embeddings
            embeddings = self.generate_embeddings(chunks)
            
            # Store chunks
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
            await db.commit()
            
            return document
            
        except Exception as e:
            document.status = DocumentStatus.FAILED
            await db.commit()
            raise e
    
    async def ingest_url(
        self,
        db: AsyncSession,
        url: str,
        filename: str
    ) -> Document:
        """Ingest a URL into the database."""
        # Create document record
        document = Document(
            filename=filename,
            file_type="url",
            url=url,
            status=DocumentStatus.PROCESSING
        )
        db.add(document)
        await db.commit()
        await db.refresh(document)
        
        try:
            # Load URL
            texts = self.load_url(url)
            
            # Chunk text
            chunks = self.chunk_text(texts)
            
            # Generate embeddings
            embeddings = self.generate_embeddings(chunks)
            
            # Store chunks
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
            await db.commit()
            
            return document
            
        except Exception as e:
            document.status = DocumentStatus.FAILED
            await db.commit()
            raise e
