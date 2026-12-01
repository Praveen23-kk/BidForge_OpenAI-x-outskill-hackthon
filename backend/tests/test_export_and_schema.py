from sqlalchemy import create_engine, inspect, text

from app.core import database
from app.services.export_service import ExportService

SECTIONS = [
    {"title": "1. Executive Summary", "content": "## Summary\nThis is a **bold** claim [1].\n- First point\n- Second point"},
    {"title": "2. Technical Approach", "content": "Plain paragraph with *emphasis*."},
]


def test_generate_docx_writes_a_word_file(tmp_path):
    path = tmp_path / "proposal.docx"
    ExportService.generate_docx("Test Proposal", SECTIONS, str(path))

    assert path.read_bytes()[:2] == b"PK"

    from docx import Document
    text_content = "\n".join(paragraph.text for paragraph in Document(str(path)).paragraphs)
    assert "Test Proposal" in text_content
    assert "1. Executive Summary" in text_content
    assert "First point" in text_content


def test_generate_pdf_writes_a_pdf_file(tmp_path):
    path = tmp_path / "proposal.pdf"
    ExportService.generate_pdf("Test Proposal", SECTIONS, str(path))

    assert path.read_bytes()[:5] == b"%PDF-"


def test_ensure_schema_adds_citations_to_an_old_database(tmp_path, monkeypatch):
    old_engine = create_engine("sqlite:///" + str(tmp_path / "old.db").replace("\\", "/"))
    with old_engine.begin() as connection:
        connection.execute(text("CREATE TABLE proposals (id VARCHAR(36) PRIMARY KEY, title VARCHAR(255))"))
    monkeypatch.setattr(database, "engine", old_engine)

    database.ensure_schema()
    database.ensure_schema()  # running it again must be harmless

    columns = {column["name"] for column in inspect(old_engine).get_columns("proposals")}
    assert "citations" in columns
    old_engine.dispose()
