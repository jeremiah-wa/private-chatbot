import ollama
import asyncio
from typing import Optional
import httpx

class LLMService:
    def __init__(self, model_name: str = "llama2", base_url: str = "http://localhost:11434"):
        """Initialize LLM service with Ollama"""
        self.model_name = model_name
        self.base_url = base_url
        self.client = ollama.Client(host=base_url)
    
    async def generate_response(self, prompt: str) -> str:
        """Generate response without context (no RAG)"""
        try:
            response = await asyncio.to_thread(
                self.client.generate,
                model=self.model_name,
                prompt=prompt
            )
            return response['response']
        except Exception as e:
            # Fallback to a simple response if Ollama is not available
            return f"I'm sorry, I'm currently unable to process your request. Please ensure Ollama is running with the {self.model_name} model. Error: {str(e)}"
    
    async def generate_response_with_context(self, query: str, context: str) -> str:
        """Generate response with RAG context"""
        prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so and provide a general response.

Context:
{context}

Question: {query}

Answer:"""
        
        try:
            response = await asyncio.to_thread(
                self.client.generate,
                model=self.model_name,
                prompt=prompt
            )
            return response['response']
        except Exception as e:
            return f"I'm sorry, I'm currently unable to process your request. Please ensure Ollama is running with the {self.model_name} model. Error: {str(e)}"
    
    def is_available(self) -> bool:
        """Check if Ollama service is available"""
        try:
            # Try to list models to check if Ollama is running
            models = self.client.list()
            return True
        except:
            return False
    
    def list_available_models(self) -> list:
        """List available models in Ollama"""
        try:
            models = self.client.list()
            return [model['name'] for model in models['models']]
        except:
            return []
    
    def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama registry"""
        try:
            self.client.pull(model_name)
            return True
        except:
            return False
    
    def set_model(self, model_name: str):
        """Change the current model"""
        self.model_name = model_name
