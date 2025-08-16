import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Optional
import os
from pathlib import Path

# Disable ChromaDB telemetry completely
os.environ["ANONYMIZED_TELEMETRY"] = "False"

class CustomEmbeddingFunction:
    def __init__(self, model_name: str):
        self.model = SentenceTransformer(model_name)
    
    def __call__(self, input: List[str]) -> List[List[float]]:
        embeddings = self.model.encode(input)
        return embeddings.tolist()

class VectorStoreService:
    def __init__(self, collection_name: str = "documents", persist_directory: str = "./chroma_db", embedding_model: str = "all-MiniLM-L6-v2"):
        """Initialize ChromaDB with local persistence"""
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(exist_ok=True)
        
        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize embedding function with proper interface
        self.embedding_function = CustomEmbeddingFunction(embedding_model)
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(
                name=collection_name,
                embedding_function=self.embedding_function
            )
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                embedding_function=self.embedding_function
            )
    
    def add_documents(self, documents: List[dict]):
        """Add documents to the vector store"""
        if not documents:
            return
        
        texts = [doc['content'] for doc in documents]
        metadatas = [doc['metadata'] for doc in documents]
        ids = [f"doc_{i}_{hash(doc['content'])}" for i, doc in enumerate(documents)]
        
        self.collection.add(
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
    
    def similarity_search(self, query: str, k: int = 3) -> List[dict]:
        """Search for similar documents"""
        results = self.collection.query(
            query_texts=[query],
            n_results=k
        )
        
        documents = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if results['metadatas'][0] else {}
                documents.append({
                    'page_content': doc,
                    'metadata': metadata
                })
        
        return documents
    
    def get_collection_count(self) -> int:
        """Get the number of documents in the collection"""
        return self.collection.count()
    
    def delete_collection(self):
        """Delete the entire collection"""
        self.client.delete_collection(self.collection.name)
    
    def reset_collection(self):
        """Reset the collection (delete all documents)"""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.create_collection(
            name=self.collection.name,
            embedding_function=self.embedding_function
        )
    
    def delete_documents_by_source(self, source_filename: str) -> int:
        """Delete all documents with matching source filename"""
        try:
            # Get all documents in the collection
            all_docs = self.collection.get()
            
            # Find IDs of documents with matching source
            ids_to_delete = []
            if all_docs['metadatas']:
                for i, metadata in enumerate(all_docs['metadatas']):
                    if metadata and metadata.get('source', '').endswith(source_filename):
                        ids_to_delete.append(all_docs['ids'][i])
            
            # Delete the matching documents
            if ids_to_delete:
                self.collection.delete(ids=ids_to_delete)
                return len(ids_to_delete)
            
            return 0
            
        except Exception as e:
            print(f"Error deleting documents by source: {e}")
            return 0
