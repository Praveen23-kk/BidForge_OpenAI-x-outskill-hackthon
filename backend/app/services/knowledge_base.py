import os
import uuid
import sys
from typing import List, Dict, Any, Optional
import chromadb

# Ensure backend folder is in path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.core.vector_store import get_embedding, get_knowledge_collection


class KnowledgeBaseService:
    def __init__(self, collection_name: str = "bidforge_knowledge_base"):
        """
        Initializes the Knowledge Base Service.
        Integrates with the ChromaDB persistent collection.
        """
        self.collection_name = collection_name
        self.valid_categories = {"past_proposal", "certification", "resume", "case_study"}

    def chunk_text(self, text: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> List[str]:
        """
        Splits text content into overlapping semantic chunk windows.
        """
        if not text:
            return []
            
        words = text.split()
        chunks = []
        
        # Approximate words counts (~1000 chars is ~180 words)
        words_per_chunk = chunk_size // 6
        words_overlap = chunk_overlap // 6
        
        if words_per_chunk <= 0:
            words_per_chunk = 50
        if words_overlap >= words_per_chunk:
            words_overlap = words_per_chunk // 3

        idx = 0
        while idx < len(words):
            chunk_words = words[idx:idx + words_per_chunk]
            chunks.append(" ".join(chunk_words))
            idx += (words_per_chunk - words_overlap)

        return chunks

    def add_document(self, text: str, title: str, category: str, doc_id: Optional[str] = None) -> str:
        """
        Chunks the document text, generates vector embeddings, and registers the chunks
        with category metadata inside ChromaDB.
        
        Args:
            text: Raw text content of the document.
            title: Name or file basename of the source asset.
            category: Must be one of 'past_proposal', 'certification', 'resume', 'case_study'.
            doc_id: Optional unique identifier.
        """
        if category not in self.valid_categories:
            raise ValueError(
                f"Invalid category '{category}'. Must be one of: {self.valid_categories}"
            )

        if not doc_id:
            doc_id = f"doc_{uuid.uuid4().hex[:10]}"

        # 1. Chunk document
        chunks = self.chunk_text(text)
        if not chunks:
            return doc_id

        # 2. Get Chroma Collection
        collection = get_knowledge_collection()
        
        ids = []
        embeddings = []
        metadatas = []
        documents = []

        print(f"Vectorizing '{title}' ({category}) into {len(chunks)} chunks...")
        
        # 3. Vectorize and prepare payload batch
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{idx}"
            chunk_embedding = get_embedding(chunk)
            
            ids.append(chunk_id)
            embeddings.append(chunk_embedding)
            documents.append(chunk)
            metadatas.append({
                "doc_id": doc_id,
                "title": title,
                "category": category,
                "chunk_index": idx
            })

        # 4. Ingest into ChromaDB
        collection.add(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )
        
        print(f"[OK] Ingested document '{title}' successfully.")
        return doc_id

    def retrieve_context(
        self, 
        query: str, 
        category: Optional[str] = None, 
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Queries ChromaDB for context chunks matching the semantic intent.
        
        Args:
            query: The search term or rfp section instruction text.
            category: Optional filter (e.g. search only 'resume' or 'certification').
            n_results: Max hits to return.
        """
        collection = get_knowledge_collection()
        query_vector = get_embedding(query)
        
        where_clause = {}
        if category:
            if category not in self.valid_categories:
                raise ValueError(f"Invalid filter category. Must be one of: {self.valid_categories}")
            where_clause = {"category": category}

        results = collection.query(
            query_embeddings=[query_vector],
            n_results=n_results,
            where=where_clause if where_clause else None
        )

        formatted_matches = []
        if results and results["documents"] and len(results["documents"][0]) > 0:
            for idx in range(len(results["documents"][0])):
                formatted_matches.append({
                    "chunk_id": results["ids"][0][idx],
                    "text": results["documents"][0][idx],
                    "metadata": results["metadatas"][0][idx],
                    "score": results["distances"][0][idx] if "distances" in results and results["distances"] else None
                })

        return formatted_matches

    def delete_document(self, doc_id: str):
        """
        Purges all document vector chunks from ChromaDB.
        """
        collection = get_knowledge_collection()
        collection.delete(where={"doc_id": doc_id})
        print(f"Purged document '{doc_id}' from vector database.")


if __name__ == "__main__":
    # In-memory integration verification test
    print("Testing KnowledgeBaseService...")
    service = KnowledgeBaseService()
    
    # 1. Test Ingestion
    test_resume = "Alice Jones has 8 years of cloud architecture experience. Certified in AWS and Scrum."
    doc_id = service.add_document(test_resume, "Alice_CV.txt", "resume")
    
    # 2. Test Semantic Retrieval
    matches = service.retrieve_context("AWS Cloud Architect", category="resume", n_results=1)
    if len(matches) > 0:
        print(f"Match Found: '{matches[0]['text']}'")
        # Cleanup
        service.delete_document(doc_id)
        print("KnowledgeBaseService verified successfully!")
    else:
        print("Verification failed: Context not retrieved.")
        sys.exit(1)
