"""
Test setup: every test run uses a throwaway SQLite database and ChromaDB folder,
no API keys, and a small deterministic embedding so nothing calls the network.
"""
import hashlib
import math
import os
import re
import sys
import tempfile
import uuid

_TMP_DIR = tempfile.mkdtemp(prefix="bidforge_test_")
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP_DIR, "test.db").replace("\\", "/")
os.environ["CHROMA_PERSIST_DIR"] = os.path.join(_TMP_DIR, "chroma")
os.environ["OPENAI_API_KEY"] = ""
os.environ["MISTRAL_API_KEY"] = ""

# Make "app" importable when pytest is started from the backend folder or the repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

EMBEDDING_SIZE = 256


def fake_embedding(text: str, model: str = "test") -> list:
    """Bag-of-words hashing embedding: texts that share words get nearby vectors."""
    vector = [0.0] * EMBEDDING_SIZE
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        bucket = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16) % EMBEDDING_SIZE
        vector[bucket] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


@pytest.fixture(autouse=True)
def offline_embeddings(monkeypatch):
    from app.core import vector_store
    monkeypatch.setattr(vector_store, "get_embedding", fake_embedding)


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client):
    """Registers a fresh user and returns its Authorization header."""
    email = f"user_{uuid.uuid4().hex[:10]}@example.com"
    password = "test-password-123"
    response = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Test User",
    })
    assert response.status_code == 201, response.text
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def seeded_proposal(client, auth_headers):
    """Seeds the sample knowledge base and RFP, and creates an empty proposal for it."""
    response = client.post("/api/v1/knowledge/seed", headers=auth_headers)
    assert response.status_code == 201, response.text
    response = client.post("/api/v1/rfps/seed", headers=auth_headers)
    assert response.status_code == 201, response.text
    rfp = response.json()
    response = client.post(
        "/api/v1/proposals/",
        json={"rfp_id": rfp["id"], "title": "Transit Telemetry Bid"},
        headers=auth_headers,
    )
    assert response.status_code == 201, response.text
    return {"rfp": rfp, "proposal": response.json()}
