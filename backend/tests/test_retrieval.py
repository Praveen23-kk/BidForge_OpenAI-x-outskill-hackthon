import uuid

import pytest

from app.core.vector_store import add_to_vector_store, delete_from_vector_store
from app.services.retrieval import retrieve_sources, to_citations, SNIPPET_LENGTH

DOCS = [
    ("Security_Policy.txt", "boilerplates",
     "All data is protected with AES-256 encryption at rest and TLS 1.3 encryption in transit."),
    ("CV_Lead_Architect.txt", "resume",
     "The lead architect holds a doctorate and has fifteen years of embedded systems experience."),
    ("Case_Study_Harbor_City.txt", "case_study",
     "The Harbor City ferry tracking project was delivered two months early and under budget."),
]


@pytest.fixture
def indexed_docs():
    """Adds the documents under a category of their own so other tests' data cannot interfere."""
    category = f"test_{uuid.uuid4().hex[:8]}"
    ids = []
    for position, (title, _, text) in enumerate(DOCS):
        chunk_id = f"{category}_{position}"
        add_to_vector_store(
            text,
            {"kb_id": f"kb_{position}", "title": title, "category": category, "chunk_index": 0},
            chunk_id,
        )
        ids.append(chunk_id)
    yield category
    for chunk_id in ids:
        delete_from_vector_store(chunk_id)


def test_best_match_is_ranked_first(indexed_docs):
    sources = retrieve_sources("What encryption protects data in transit?", n_results=3, category=indexed_docs)

    assert len(sources) == 3
    assert sources[0]["title"] == "Security_Policy.txt"


def test_sources_are_numbered_from_one(indexed_docs):
    sources = retrieve_sources("ferry tracking project delivered early", n_results=3, category=indexed_docs)

    assert [source["index"] for source in sources] == [1, 2, 3]
    assert sources[0]["title"] == "Case_Study_Harbor_City.txt"
    assert sources[0]["kb_id"] == "kb_2"
    assert sources[0]["chunk_index"] == 0


def test_n_results_limits_the_number_of_sources(indexed_docs):
    assert len(retrieve_sources("architect experience", n_results=1, category=indexed_docs)) == 1


def test_unknown_category_returns_no_sources(indexed_docs):
    assert retrieve_sources("encryption", category="category_that_does_not_exist") == []


def test_to_citations_replaces_text_with_snippet():
    long_text = "word " * 200
    citations = to_citations([{
        "index": 1, "chunk_id": "c1", "kb_id": "kb1", "title": "Doc.txt",
        "category": "resume", "chunk_index": 0, "distance": 0.2, "text": long_text,
    }])

    assert "text" not in citations[0]
    assert citations[0]["title"] == "Doc.txt"
    assert citations[0]["snippet"].endswith("...")
    assert len(citations[0]["snippet"]) <= SNIPPET_LENGTH + 3


def test_to_citations_keeps_short_text_whole():
    citations = to_citations([{"index": 1, "title": "Doc.txt", "text": "Short   text\nhere."}])
    assert citations[0]["snippet"] == "Short text here."
