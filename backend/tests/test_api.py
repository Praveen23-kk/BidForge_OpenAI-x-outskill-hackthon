import json
import uuid

SEED_TITLES = {
    "Telemetry_Bids_Municipal_Transit_2025.txt",
    "CV_Dr_Sarah_Chen_IoT_Architect.txt",
    "BidForge_Corporate_SLA_and_Cybersecurity_Framework.txt",
}

SECURITY_SECTION = {
    "section_id": "sec_4",
    "section_title": "4. Data Security & Cyber Governance",
    "requirements": "Provide ISO 27001 certification credentials and address encryption in transit.",
}


def parse_sse(body: str):
    """Parses a server-sent event stream into a list of (event, data) pairs."""
    events = []
    for block in body.strip().split("\n\n"):
        event, data = None, None
        for line in block.split("\n"):
            if line.startswith("event: "):
                event = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        events.append((event, data))
    return events


def test_status_endpoint(client):
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_protected_routes_need_a_token(client):
    assert client.get("/api/v1/rfps/").status_code == 401
    assert client.get(f"/api/v1/proposals/{uuid.uuid4()}").status_code == 401


def test_login_with_wrong_password_is_rejected(client, auth_headers):
    me = client.get("/api/v1/auth/me", headers=auth_headers).json()
    response = client.post("/api/v1/auth/login", data={"username": me["email"], "password": "wrong"})
    assert response.status_code == 401


def test_register_rejects_duplicate_email(client, auth_headers):
    me = client.get("/api/v1/auth/me", headers=auth_headers).json()
    response = client.post("/api/v1/auth/register", json={
        "email": me["email"], "password": "another-password", "full_name": "Copy",
    })
    assert response.status_code == 400


def test_generate_section_returns_citations(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]

    response = client.post(
        f"/api/v1/proposals/{proposal_id}/sections/generate",
        json=SECURITY_SECTION,
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["draft_content"]["sec_4"]

    citations = body["citations"]["sec_4"]
    assert citations
    assert [citation["index"] for citation in citations] == list(range(1, len(citations) + 1))
    assert {citation["title"] for citation in citations} <= SEED_TITLES
    # The security framework document is the one that mentions ISO 27001 and encryption in transit
    assert citations[0]["title"] == "BidForge_Corporate_SLA_and_Cybersecurity_Framework.txt"
    assert all(citation["snippet"] for citation in citations)


def test_citations_are_stored_with_the_proposal(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    client.post(f"/api/v1/proposals/{proposal_id}/sections/generate", json=SECURITY_SECTION, headers=auth_headers)

    stored = client.get(f"/api/v1/proposals/{proposal_id}", headers=auth_headers).json()

    assert "sec_4" in stored["citations"]
    assert stored["citations"]["sec_4"][0]["kb_id"]


def test_stream_section_sends_sources_then_tokens_then_done(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]

    response = client.post(
        f"/api/v1/proposals/{proposal_id}/sections/generate/stream",
        json=SECURITY_SECTION,
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "sources"
    assert names[-1] == "done"
    assert names.count("token") > 1
    assert set(names[1:-1]) == {"token"}

    streamed_text = "".join(data["text"] for name, data in events if name == "token")
    assert events[-1][1]["content"] == streamed_text
    assert events[0][1]["citations"][0]["title"] in SEED_TITLES


def test_streamed_section_is_saved(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    response = client.post(
        f"/api/v1/proposals/{proposal_id}/sections/generate/stream",
        json=SECURITY_SECTION,
        headers=auth_headers,
    )
    done = parse_sse(response.text)[-1][1]

    stored = client.get(f"/api/v1/proposals/{proposal_id}", headers=auth_headers).json()

    assert stored["draft_content"]["sec_4"] == done["content"]
    assert stored["citations"]["sec_4"]


def test_stream_for_unknown_proposal_is_404(client, auth_headers):
    response = client.post(
        f"/api/v1/proposals/{uuid.uuid4()}/sections/generate/stream",
        json=SECURITY_SECTION,
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_other_users_cannot_read_a_proposal(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    email = f"other_{uuid.uuid4().hex[:10]}@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "other-password", "full_name": "Other"})
    token = client.post("/api/v1/auth/login", data={"username": email, "password": "other-password"}).json()
    other_headers = {"Authorization": f"Bearer {token['access_token']}"}

    assert client.get(f"/api/v1/proposals/{proposal_id}", headers=other_headers).status_code == 404


def test_manual_edit_merges_into_existing_sections(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    client.patch(f"/api/v1/proposals/{proposal_id}", json={"draft_content": {"sec_1": "Summary"}}, headers=auth_headers)
    response = client.patch(
        f"/api/v1/proposals/{proposal_id}", json={"draft_content": {"sec_2": "Architecture"}}, headers=auth_headers
    )

    assert response.json()["draft_content"] == {"sec_1": "Summary", "sec_2": "Architecture"}


def test_export_empty_proposal_is_rejected(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    response = client.post(f"/api/v1/proposals/{proposal_id}/export", headers=auth_headers)
    assert response.status_code == 400


def test_export_docx_after_generating(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    client.post(f"/api/v1/proposals/{proposal_id}/sections/generate", json=SECURITY_SECTION, headers=auth_headers)

    response = client.post(f"/api/v1/proposals/{proposal_id}/export", headers=auth_headers)

    assert response.status_code == 200
    assert response.content[:2] == b"PK"  # DOCX files are zip archives


def test_seeded_rfp_has_compliance_items(client, auth_headers, seeded_proposal):
    rfp_id = seeded_proposal["rfp"]["id"]
    items = client.get(f"/api/v1/compliance/rfp/{rfp_id}", headers=auth_headers).json()

    assert len(items) == 5
    assert {item["requirement_code"] for item in items} == {"REQ-1", "REQ-2", "REQ-3", "REQ-4", "REQ-5"}


def test_compliance_verify_updates_statuses(client, auth_headers, seeded_proposal):
    proposal_id = seeded_proposal["proposal"]["id"]
    client.post(f"/api/v1/proposals/{proposal_id}/sections/generate", json=SECURITY_SECTION, headers=auth_headers)

    response = client.post("/api/v1/compliance/verify", json={"proposal_id": proposal_id}, headers=auth_headers)

    assert response.status_code == 200, response.text
    assert all(item["status"] != "unresolved" for item in response.json())
