import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from services.vector_store import VectorStoreService, CustomEmbeddingFunction

class TestCustomEmbeddingFunction:
    """Test custom embedding function"""
    
    @pytest.fixture
    def embedding_function(self):
        """Create embedding function instance"""
        with patch('services.vector_store.SentenceTransformer') as mock_transformer:
            mock_model = Mock()
            # Return numpy array to match real SentenceTransformer behavior
            mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
            mock_transformer.return_value = mock_model
            return CustomEmbeddingFunction("test-model")
    
    def test_initialization(self, embedding_function):
        """Test embedding function initialization"""
        assert embedding_function.model is not None
    
    def test_call_method(self, embedding_function):
        """Test embedding function call"""
        texts = ["test text 1", "test text 2"]
        result = embedding_function(texts)
        
        assert np.array_equal(result, np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]))
        embedding_function.model.encode.assert_called_once_with(texts)

class TestVectorStoreService:
    """Test vector store service functionality"""
    
    @pytest.fixture
    def temp_chroma_dir(self):
        """Create temporary directory for ChromaDB"""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def vector_store(self, temp_chroma_dir):
        """Create vector store instance with mocked ChromaDB"""
        with patch('services.vector_store.chromadb.PersistentClient') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            
            # Mock collection methods
            mock_collection.add = Mock()
            mock_collection.query = Mock()
            mock_collection.count = Mock(return_value=5)
            mock_collection.name = "test_collection"
            
            # Mock client methods
            mock_client.get_collection = Mock(side_effect=Exception("Collection not found"))
            mock_client.create_collection = Mock(return_value=mock_collection)
            mock_client.delete_collection = Mock()
            
            mock_client_class.return_value = mock_client
            
            with patch('services.vector_store.CustomEmbeddingFunction'):
                store = VectorStoreService(
                    collection_name="test_collection",
                    persist_directory=str(temp_chroma_dir),
                    embedding_model="test-model"
                )
                store.collection = mock_collection
                store.client = mock_client
                yield store
    
    def test_initialization(self, vector_store, temp_chroma_dir):
        """Test vector store initialization"""
        assert vector_store.persist_directory == temp_chroma_dir
        assert vector_store.collection is not None
        assert vector_store.embedding_function is not None
    
    def test_add_documents_empty(self, vector_store):
        """Test adding empty documents list"""
        vector_store.add_documents([])
        vector_store.collection.add.assert_not_called()
    
    def test_add_documents_success(self, vector_store):
        """Test adding documents successfully"""
        documents = [
            {
                'content': 'Test content 1',
                'metadata': {'source': 'test1.txt', 'chunk_index': 0}
            },
            {
                'content': 'Test content 2',
                'metadata': {'source': 'test2.txt', 'chunk_index': 1}
            }
        ]
        
        vector_store.add_documents(documents)
        
        vector_store.collection.add.assert_called_once()
        call_args = vector_store.collection.add.call_args[1]
        
        assert call_args['documents'] == ['Test content 1', 'Test content 2']
        assert len(call_args['metadatas']) == 2
        assert len(call_args['ids']) == 2
    
    def test_similarity_search_with_results(self, vector_store):
        """Test similarity search with results"""
        mock_results = {
            'documents': [['Document 1', 'Document 2']],
            'metadatas': [[
                {'source': 'test1.txt', 'chunk_index': 0},
                {'source': 'test2.txt', 'chunk_index': 1}
            ]]
        }
        
        vector_store.collection.query.return_value = mock_results
        
        results = vector_store.similarity_search("test query", k=2)
        
        assert len(results) == 2
        assert results[0]['page_content'] == 'Document 1'
        assert results[0]['metadata']['source'] == 'test1.txt'
        assert results[1]['page_content'] == 'Document 2'
        assert results[1]['metadata']['source'] == 'test2.txt'
        
        vector_store.collection.query.assert_called_once_with(
            query_texts=["test query"],
            n_results=2
        )
    
    def test_similarity_search_no_results(self, vector_store):
        """Test similarity search with no results"""
        mock_results = {
            'documents': [[]],
            'metadatas': [[]]
        }
        
        vector_store.collection.query.return_value = mock_results
        
        results = vector_store.similarity_search("test query")
        
        assert results == []
    
    def test_similarity_search_empty_response(self, vector_store):
        """Test similarity search with empty response"""
        mock_results = {
            'documents': None,
            'metadatas': None
        }
        
        vector_store.collection.query.return_value = mock_results
        
        results = vector_store.similarity_search("test query")
        
        assert results == []
    
    def test_get_collection_count(self, vector_store):
        """Test getting collection count"""
        count = vector_store.get_collection_count()
        
        assert count == 5
        vector_store.collection.count.assert_called_once()
    
    def test_delete_collection(self, vector_store):
        """Test deleting collection"""
        vector_store.delete_collection()
        
        vector_store.client.delete_collection.assert_called_once_with("test_collection")
    
    def test_reset_collection(self, vector_store):
        """Test resetting collection"""
        new_mock_collection = Mock()
        new_mock_collection.name = "test_collection"
        vector_store.client.create_collection.return_value = new_mock_collection
        
        vector_store.reset_collection()
        
        # Should delete old collection
        vector_store.client.delete_collection.assert_called_with("test_collection")
        
        # Should create new collection
        vector_store.client.create_collection.assert_called_with(
            name="test_collection",
            embedding_function=vector_store.embedding_function
        )
        
        # Should update collection reference
        assert vector_store.collection == new_mock_collection
    
    def test_existing_collection_retrieval(self, temp_chroma_dir):
        """Test retrieving existing collection"""
        with patch('services.vector_store.chromadb.PersistentClient') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            
            # Mock successful collection retrieval
            mock_client.get_collection = Mock(return_value=mock_collection)
            mock_client_class.return_value = mock_client
            
            with patch('services.vector_store.CustomEmbeddingFunction'):
                store = VectorStoreService(
                    collection_name="existing_collection",
                    persist_directory=str(temp_chroma_dir)
                )
                
                # Should try to get existing collection first
                mock_client.get_collection.assert_called_once()
                mock_client.create_collection.assert_not_called()
                assert store.collection == mock_collection
