from app.services.parser_service import PDFParserService


def test_chunk_text_covers_every_word():
    words = [f"word{i}" for i in range(500)]
    chunks = PDFParserService.chunk_text(" ".join(words), chunk_size=300, chunk_overlap=60)

    assert len(chunks) > 1
    seen = set()
    for chunk in chunks:
        seen.update(chunk.split())
    assert seen == set(words)


def test_chunk_text_overlaps_neighbouring_chunks():
    words = [f"word{i}" for i in range(200)]
    chunks = PDFParserService.chunk_text(" ".join(words), chunk_size=300, chunk_overlap=60)

    first, second = chunks[0].split(), chunks[1].split()
    # 60 characters of overlap is about 10 words
    assert first[-10:] == second[:10]


def test_chunk_text_respects_chunk_size():
    text = "lorem " * 1000
    chunks = PDFParserService.chunk_text(text, chunk_size=600, chunk_overlap=0)
    assert all(len(chunk.split()) <= 100 for chunk in chunks)


def test_chunk_text_empty_input():
    assert PDFParserService.chunk_text("") == []


def test_short_text_is_one_chunk():
    assert PDFParserService.chunk_text("A short capability statement.") == ["A short capability statement."]
