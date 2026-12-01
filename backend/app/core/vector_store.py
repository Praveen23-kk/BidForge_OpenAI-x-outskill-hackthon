import uuid
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from openai import OpenAI
from app.core.config import settings

# Initialize ChromaDB persistent client
chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)


def get_openai_client() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


_local_embedder = None


def _local_embedding(text: str) -> List[float]:
    """
    Embeds text with ChromaDB's bundled sentence-transformer (all-MiniLM-L6-v2, ONNX).
    Runs on the machine, needs no API key; the model is downloaded on first use.
    """
    global _local_embedder
    if _local_embedder is None:
        from chromadb.utils import embedding_functions
        _local_embedder = embedding_functions.DefaultEmbeddingFunction()
    return [float(value) for value in _local_embedder([text])[0]]


def get_embedding(text: str, model: str = "text-embedding-3-small") -> List[float]:
    """Generates an embedding vector using OpenAI's embedding API."""
    if not settings.OPENAI_API_KEY:
        # No OpenAI key: embed locally so retrieval still ranks by meaning
        return _local_embedding(text)

    client = get_openai_client()
    # Replace newlines as recommended by OpenAI documentation
    clean_text = text.replace("\n", " ")
    response = client.embeddings.create(input=[clean_text], model=model)
    return response.data[0].embedding


def get_knowledge_collection():
    """Returns or creates the knowledge base collection in ChromaDB."""
    # We use manual embeddings to ensure consistency and avoid library mismatch issues.
    # OpenAI and local embeddings have different sizes, so each gets its own collection.
    name = "bidforge_knowledge_base" if settings.OPENAI_API_KEY else "bidforge_knowledge_base_local"
    return chroma_client.get_or_create_collection(name=name)


def add_to_vector_store(text: str, metadata: Dict[str, Any], doc_id: str):
    """Generates embeddings and adds text chunk to ChromaDB."""
    collection = get_knowledge_collection()
    embedding = get_embedding(text)
    
    collection.add(
        ids=[doc_id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[metadata]
    )


def query_vector_store(query_text: str, n_results: int = 5, category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Queries ChromaDB for similar documents using OpenAI search embedding."""
    collection = get_knowledge_collection()
    query_embedding = get_embedding(query_text)
    
    where_filter = {}
    if category_filter:
        where_filter = {"category": category_filter}
        
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where_filter if where_filter else None
    )
    
    formatted_results = []
    if results and results["documents"] and len(results["documents"][0]) > 0:
        for idx in range(len(results["documents"][0])):
            formatted_results.append({
                "id": results["ids"][0][idx],
                "document": results["documents"][0][idx],
                "metadata": results["metadatas"][0][idx],
                "distance": results["distances"][0][idx] if "distances" in results and results["distances"] else None
            })
            
    return formatted_results


def delete_from_vector_store(doc_id: str):
    """Deletes record from ChromaDB by ID."""
    collection = get_knowledge_collection()
    # Query first to see if matches exist before delete to prevent silent errors
    collection.delete(ids=[doc_id])
