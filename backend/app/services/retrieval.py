from typing import List, Dict, Any, Optional

from app.core.vector_store import query_vector_store

SNIPPET_LENGTH = 240


def retrieve_sources(query: str, n_results: int = 5, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Retrieves knowledge base chunks for a query and returns them as numbered sources.
    The number ("index") is the one the model is asked to cite as [1], [2], ...
    """
    results = query_vector_store(query_text=query, n_results=n_results, category_filter=category)

    sources = []
    for position, res in enumerate(results, start=1):
        metadata = res.get("metadata") or {}
        text = res.get("document") or ""
        sources.append({
            "index": position,
            "chunk_id": res.get("id"),
            "kb_id": metadata.get("kb_id") or metadata.get("doc_id"),
            "title": metadata.get("title") or "Untitled source",
            "category": metadata.get("category"),
            "chunk_index": metadata.get("chunk_index"),
            "distance": res.get("distance"),
            "text": text,
        })
    return sources


def to_citations(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Converts retrieved sources into the citation records stored with a proposal section
    and returned to the client. The full chunk text is replaced by a short snippet.
    """
    citations = []
    for source in sources:
        text = " ".join((source.get("text") or "").split())
        snippet = text if len(text) <= SNIPPET_LENGTH else text[:SNIPPET_LENGTH].rstrip() + "..."
        citation = {key: value for key, value in source.items() if key != "text"}
        citation["snippet"] = snippet
        citations.append(citation)
    return citations
