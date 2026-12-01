from app.services.ai_service import AIService


def test_prompt_numbers_each_source():
    prompt = AIService.build_section_prompt(
        rfp_title="Transit RFP",
        section_title="Security",
        section_requirements="Explain encryption.",
        kb_chunks=["We use AES-256.", "We are ISO 27001 certified."],
        source_titles=["Security_Policy.txt", "Certificates.txt"],
    )

    assert "[1] Source: Security_Policy.txt\nWe use AES-256." in prompt
    assert "[2] Source: Certificates.txt\nWe are ISO 27001 certified." in prompt
    assert "cite it with that snippet's bracketed number" in prompt


def test_prompt_without_titles_still_numbers_sources():
    prompt = AIService.build_section_prompt("RFP", "Section", "Reqs", ["Only chunk."])
    assert "[1]\nOnly chunk." in prompt


def test_prompt_says_when_there_is_no_context():
    prompt = AIService.build_section_prompt("RFP", "Section", "Reqs", [])
    assert "No knowledge base snippets were found" in prompt


def test_prompt_includes_user_instructions():
    prompt = AIService.build_section_prompt("RFP", "Section", "Reqs", [], additional_context="Keep it short.")
    assert "Keep it short." in prompt


def test_generation_without_api_keys_returns_mock():
    text = AIService.generate_proposal_section("RFP", "Technical Approach", "Explain stages.", ["chunk"])
    assert text.startswith("### Technical Approach")
    assert "Explain stages." in text


def test_streaming_yields_the_same_text_in_pieces():
    pieces = list(AIService.stream_proposal_section("RFP", "Technical Approach", "Explain stages.", ["chunk"]))
    whole = AIService.generate_proposal_section("RFP", "Technical Approach", "Explain stages.", ["chunk"])

    assert len(pieces) > 1
    assert "".join(pieces) == whole


def test_compliance_checklist_mock_has_required_fields():
    items = AIService.generate_compliance_checklist("The contractor must provide a PMP certified manager.")
    assert items
    for item in items:
        assert {"requirement_code", "description", "mandatory"} <= set(item)


def test_compliance_audit_mock_returns_one_result_per_item():
    items = [
        {"requirement_code": "REQ-1", "description": "First"},
        {"requirement_code": "REQ-2", "description": "Second"},
    ]
    results = AIService.verify_proposal_compliance("Draft text", items)

    assert [result["requirement_code"] for result in results] == ["REQ-1", "REQ-2"]
    assert all(result["status"] in {"met", "partial", "failed"} for result in results)
