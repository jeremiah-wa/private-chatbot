from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import os
from pathlib import Path

from config import Config
from services.vector_store import VectorStoreService
from services.llm_service import LLMService
from services.document_processor import DocumentProcessor

# Ensure required directories exist
Config.ensure_directories()

app = FastAPI(title="Private Chatbot API", version="1.0.0")

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
vector_store = VectorStoreService(
    collection_name=Config.COLLECTION_NAME,
    persist_directory=Config.CHROMA_PERSIST_DIRECTORY,
    embedding_model=Config.EMBEDDING_MODEL
)
llm_service = LLMService(
    model_name=Config.DEFAULT_MODEL,
    base_url=Config.OLLAMA_BASE_URL
)
doc_processor = DocumentProcessor(
    chunk_size=Config.CHUNK_SIZE,
    chunk_overlap=Config.CHUNK_OVERLAP
)

# Pydantic models
class ChatMessage(BaseModel):
    message: str
    use_rag: bool = True

class ChatResponse(BaseModel):
    response: str
    sources: Optional[List[str]] = None

class DocumentInfo(BaseModel):
    filename: str
    size: int
    status: str

@app.get("/")
async def root():
    return {"message": "Private Chatbot API is running"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatMessage):
    """Main chat endpoint with RAG support"""
    try:
        if request.use_rag:
            # Retrieve relevant documents
            relevant_docs = vector_store.similarity_search(request.message, k=3)
            context = "\n".join([doc.page_content for doc in relevant_docs])
            sources = [doc.metadata.get("source", "Unknown") for doc in relevant_docs]
            
            # Generate response with context
            response = await llm_service.generate_response_with_context(
                request.message, context
            )
            
            return ChatResponse(response=response, sources=sources)
        else:
            # Generate response without RAG
            response = await llm_service.generate_response(request.message)
            return ChatResponse(response=response)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload-document")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process documents for RAG"""
    try:
        # Save uploaded file
        upload_dir = Config.UPLOAD_DIRECTORY
        upload_dir.mkdir(exist_ok=True)
        
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process and add to vector store
        documents = doc_processor.process_document(str(file_path))
        vector_store.add_documents(documents)
        
        return {
            "message": f"Document {file.filename} uploaded and processed successfully",
            "chunks": len(documents)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents", response_model=List[DocumentInfo])
async def list_documents():
    """List all uploaded documents"""
    try:
        upload_dir = Config.UPLOAD_DIRECTORY
        if not upload_dir.exists():
            return []
        
        documents = []
        for file_path in upload_dir.iterdir():
            if file_path.is_file():
                documents.append(DocumentInfo(
                    filename=file_path.name,
                    size=file_path.stat().st_size,
                    status="processed"
                ))
        
        return documents
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/documents/{filename}")
async def delete_document(filename: str):
    """Delete a document and remove from vector store"""
    try:
        upload_dir = Config.UPLOAD_DIRECTORY
        file_path = upload_dir / filename
        
        if file_path.exists():
            # Delete from filesystem
            file_path.unlink()
            
            # Delete from vector store
            deleted_count = vector_store.delete_documents_by_source(filename)
            
            return {
                "message": f"Document {filename} deleted successfully",
                "vector_chunks_removed": deleted_count
            }
        else:
            raise HTTPException(status_code=404, detail="Document not found")
            
    except HTTPException:
        # Re-raise HTTPExceptions (like 404) without wrapping them
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "vector_store": vector_store.get_collection_count(),
        "llm_available": llm_service.is_available()
    }

if __name__ == "__main__":
    uvicorn.run(app, host=Config.API_HOST, port=Config.API_PORT)
