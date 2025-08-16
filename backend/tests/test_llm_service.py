import pytest
from unittest.mock import Mock, patch, AsyncMock
from services.llm_service import LLMService

class TestLLMService:
    """Test LLM service functionality"""
    
    @pytest.fixture
    def llm_service(self):
        """Create LLM service instance"""
        return LLMService(model_name="test-model", base_url="http://test:11434")
    
    @pytest.mark.asyncio
    async def test_generate_response_success(self, llm_service):
        """Test successful response generation"""
        with patch.object(llm_service.client, 'generate') as mock_generate:
            mock_generate.return_value = {'response': 'Test response'}
            
            result = await llm_service.generate_response("Test prompt")
            
            assert result == "Test response"
            mock_generate.assert_called_once_with(
                model="test-model",
                prompt="Test prompt"
            )
    
    @pytest.mark.asyncio
    async def test_generate_response_error(self, llm_service):
        """Test response generation with error"""
        with patch.object(llm_service.client, 'generate') as mock_generate:
            mock_generate.side_effect = Exception("Connection error")
            
            result = await llm_service.generate_response("Test prompt")
            
            assert "I'm sorry, I'm currently unable to process your request" in result
            assert "Connection error" in result
    
    @pytest.mark.asyncio
    async def test_generate_response_with_context_success(self, llm_service):
        """Test successful response generation with context"""
        with patch.object(llm_service.client, 'generate') as mock_generate:
            mock_generate.return_value = {'response': 'Contextual response'}
            
            result = await llm_service.generate_response_with_context(
                "What is this about?", 
                "This is test context"
            )
            
            assert result == "Contextual response"
            # Check that the prompt includes both context and query
            call_args = mock_generate.call_args
            assert "This is test context" in call_args[1]['prompt']
            assert "What is this about?" in call_args[1]['prompt']
    
    @pytest.mark.asyncio
    async def test_generate_response_with_context_error(self, llm_service):
        """Test response generation with context error"""
        with patch.object(llm_service.client, 'generate') as mock_generate:
            mock_generate.side_effect = Exception("Model error")
            
            result = await llm_service.generate_response_with_context(
                "Test query", 
                "Test context"
            )
            
            assert "I'm sorry, I'm currently unable to process your request" in result
            assert "Model error" in result
    
    def test_is_available_success(self, llm_service):
        """Test service availability check success"""
        with patch.object(llm_service.client, 'list') as mock_list:
            mock_list.return_value = {'models': []}
            
            result = llm_service.is_available()
            
            assert result is True
            mock_list.assert_called_once()
    
    def test_is_available_failure(self, llm_service):
        """Test service availability check failure"""
        with patch.object(llm_service.client, 'list') as mock_list:
            mock_list.side_effect = Exception("Connection failed")
            
            result = llm_service.is_available()
            
            assert result is False
    
    def test_list_available_models_success(self, llm_service):
        """Test listing available models success"""
        mock_models = {
            'models': [
                {'name': 'llama2:7b'},
                {'name': 'codellama:13b'}
            ]
        }
        
        with patch.object(llm_service.client, 'list') as mock_list:
            mock_list.return_value = mock_models
            
            result = llm_service.list_available_models()
            
            assert result == ['llama2:7b', 'codellama:13b']
            mock_list.assert_called_once()
    
    def test_list_available_models_failure(self, llm_service):
        """Test listing available models failure"""
        with patch.object(llm_service.client, 'list') as mock_list:
            mock_list.side_effect = Exception("Connection failed")
            
            result = llm_service.list_available_models()
            
            assert result == []
    
    def test_pull_model_success(self, llm_service):
        """Test pulling model success"""
        with patch.object(llm_service.client, 'pull') as mock_pull:
            mock_pull.return_value = None
            
            result = llm_service.pull_model("new-model")
            
            assert result is True
            mock_pull.assert_called_once_with("new-model")
    
    def test_pull_model_failure(self, llm_service):
        """Test pulling model failure"""
        with patch.object(llm_service.client, 'pull') as mock_pull:
            mock_pull.side_effect = Exception("Pull failed")
            
            result = llm_service.pull_model("new-model")
            
            assert result is False
    
    def test_set_model(self, llm_service):
        """Test setting model name"""
        original_model = llm_service.model_name
        
        llm_service.set_model("new-model")
        
        assert llm_service.model_name == "new-model"
        assert llm_service.model_name != original_model
    
    def test_initialization(self):
        """Test LLM service initialization"""
        service = LLMService(model_name="custom-model", base_url="http://custom:11434")
        
        assert service.model_name == "custom-model"
        assert service.base_url == "http://custom:11434"
        assert service.client is not None  # Verify client was created
