import pytest
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

class TestAPIEndpoints:
    """Test all API endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert response.json() == {"message": "Private Chatbot API is running"}
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        with patch('main.vector_store.get_collection_count') as mock_count:
            with patch('main.llm_service.is_available') as mock_available:
                mock_count.return_value = 5
                mock_available.return_value = True
                
                response = client.get("/health")
                assert response.status_code == 200
                data = response.json()
                assert "status" in data
                assert "vector_store" in data
                assert "llm_available" in data
                assert data["status"] == "healthy"
    
    def test_chat_without_rag(self, client):
        """Test chat endpoint without RAG"""
        with patch('main.llm_service.generate_response', new_callable=AsyncMock) as mock_generate:
            mock_generate.return_value = "Test response"
            
            response = client.post("/chat", json={
                "message": "Hello",
                "use_rag": False
            })
            
            assert response.status_code == 200
            data = response.json()
            assert data["response"] == "Test response"
            assert data["sources"] is None
    
    def test_chat_with_rag(self, client):
        """Test chat endpoint with RAG"""
        with patch('main.llm_service.generate_response_with_context', new_callable=AsyncMock) as mock_generate:
            with patch('main.vector_store.similarity_search') as mock_search:
                # Create a proper mock document object with attributes
                class MockDocument:
                    def __init__(self, page_content, metadata):
                        self.page_content = page_content
                        self.metadata = metadata
                
                mock_doc = MockDocument(
                    page_content='Test document content',
                    metadata={'source': 'test.pdf', 'chunk_index': 0}
                )
                
                mock_generate.return_value = "Test response with context"
                mock_search.return_value = [mock_doc]
                
                response = client.post("/chat", json={
                    "message": "What is in the document?",
                    "use_rag": True
                })
                
                assert response.status_code == 200
                data = response.json()
                assert data["response"] == "Test response with context"
                assert data["sources"] is not None
                assert len(data["sources"]) > 0
                assert data["sources"][0] == "test.pdf"
    
    def test_chat_invalid_request(self, client):
        """Test chat endpoint with invalid request"""
        response = client.post("/chat", json={})
        assert response.status_code == 422  # Validation error
    
    def test_upload_document_txt(self, client):
        """Test document upload with TXT file"""
        file_content = "This is a test document content."
        files = {"file": ("test.txt", BytesIO(file_content.encode()), "text/plain")}
        
        with patch('main.doc_processor.process_document') as mock_process:
            with patch('main.vector_store.add_documents') as mock_add:
                mock_process.return_value = [
                    {
                        'content': file_content,
                        'metadata': {'source': 'test.txt', 'chunk_index': 0}
                    }
                ]
                
                response = client.post("/upload-document", files=files)
                assert response.status_code == 200
                data = response.json()
                assert "message" in data
                assert "chunks" in data
                assert "test.txt" in data["message"]
    
    def test_upload_document_invalid_file(self, client):
        """Test document upload with invalid file type"""
        files = {"file": ("test.exe", BytesIO(b"invalid content"), "application/octet-stream")}
        
        response = client.post("/upload-document", files=files)
        assert response.status_code == 500  # Should fail processing
    
    def test_list_documents_empty(self, client):
        """Test listing documents when none exist"""
        # Ensure upload directory is empty by mocking the list_documents function
        with patch('pathlib.Path.iterdir') as mock_iterdir:
            mock_iterdir.return_value = []  # Empty directory
            response = client.get("/documents")
            assert response.status_code == 200
            assert response.json() == []
    
    def test_delete_document_not_found(self, client):
        """Test deleting non-existent document"""
        response = client.delete("/documents/nonexistent.txt")
        assert response.status_code == 404
        data = response.json()
        assert "Document not found" in data["detail"]
    
    def test_delete_document_success(self, client):
        """Test successful document deletion with vector store cleanup"""
        with patch('main.Config.UPLOAD_DIRECTORY', Path('./test_uploads')):
            with patch('pathlib.Path.exists') as mock_exists:
                with patch('pathlib.Path.unlink') as mock_unlink:
                    with patch('main.vector_store.delete_documents_by_source') as mock_delete:
                        mock_exists.return_value = True
                        mock_delete.return_value = 3  # 3 chunks removed
                        
                        response = client.delete("/documents/test.pdf")
                        
                        assert response.status_code == 200
                        data = response.json()
                        assert "test.pdf deleted successfully" in data["message"]
                        assert data["vector_chunks_removed"] == 3
                        
                        # Verify both file and vector store cleanup were called
                        mock_unlink.assert_called_once()
                        mock_delete.assert_called_once_with("test.pdf")
    
    def test_chat_error_handling(self, client):
        """Test chat endpoint error handling"""
        with patch('main.llm_service.generate_response', new_callable=AsyncMock) as mock_generate:
            mock_generate.side_effect = Exception("LLM service error")
            
            response = client.post("/chat", json={
                "message": "Hello",
                "use_rag": False
            })
            
            assert response.status_code == 500
            assert "LLM service error" in response.json()["detail"]
