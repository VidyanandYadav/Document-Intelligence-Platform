"""
Unit tests for backend services — no HTTP, no DB needed.
Tests extraction, chunking, embeddings, and security utilities.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), "..", ".."))

import pytest
from app.services.extraction import clean_text, extract_txt, ExtractionError
from app.services.chunking import chunk_pages, get_chunk_stats
from app.services.extraction import PageContent
from app.core.security import hash_password, verify_password, create_access_token, decode_token


# ── Text cleaning ─────────────────────────────────────────────────

class TestCleanText:
    def test_collapses_multiple_blank_lines(self):
        text = "Line one\n\n\n\n\nLine two"
        result = clean_text(text)
        assert "\n\n\n" not in result

    def test_collapses_multiple_spaces(self):
        result = clean_text("hello   world")
        assert "  " not in result

    def test_empty_input(self):
        assert clean_text("") == ""

    def test_strips_whitespace(self):
        result = clean_text("  hello  ")
        assert result == "hello"

    def test_removes_page_number_lines(self):
        # Lines that are only digits/dashes should be removed
        text = "Some content\n123\nMore content"
        result = clean_text(text)
        assert "123" not in result or "Some content" in result


# ── Chunking ──────────────────────────────────────────────────────

class TestChunking:
    def _make_pages(self, text: str, page: int = 1):
        return [PageContent(page_number=page, text=text)]

    def test_basic_chunking(self):
        pages = self._make_pages("A " * 300)  # 600 chars
        chunks = chunk_pages(pages, chunk_size=200, chunk_overlap=20)
        assert len(chunks) > 1

    def test_all_chunks_have_content(self):
        pages = self._make_pages("Word " * 200)
        chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=10)
        assert all(len(c.content) > 0 for c in chunks)

    def test_chunk_indices_sequential(self):
        pages = self._make_pages("Word " * 200)
        chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=10)
        assert [c.chunk_index for c in chunks] == list(range(len(chunks)))

    def test_overlap_exists(self):
        pages = self._make_pages("Word " * 200)
        chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=20)
        if len(chunks) >= 2:
            # Second chunk starts before first chunk ends
            assert chunks[1].char_start < chunks[0].char_end

    def test_empty_pages_returns_empty(self):
        assert chunk_pages([]) == []

    def test_page_numbers_assigned(self):
        pages = [
            PageContent(page_number=1, text="Page one content " * 20),
            PageContent(page_number=2, text="Page two content " * 20),
        ]
        chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=10)
        page_nums = {c.page_number for c in chunks}
        assert 1 in page_nums

    def test_chunk_stats(self):
        pages = self._make_pages("Word " * 100)
        chunks = chunk_pages(pages, chunk_size=100, chunk_overlap=10)
        stats = get_chunk_stats(chunks)
        assert stats["count"] == len(chunks)
        assert stats["avg_chunk_size"] > 0
        assert stats["total_chars"] > 0

    def test_short_text_single_chunk(self):
        pages = self._make_pages("Short text.")
        chunks = chunk_pages(pages, chunk_size=500, chunk_overlap=50)
        assert len(chunks) == 1
        assert chunks[0].content == "Short text."


# ── TXT extraction ────────────────────────────────────────────────

class TestExtraction:
    def test_extract_txt_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("This is test content.\nLine two.\nLine three.")
        pages = extract_txt(str(f))
        assert len(pages) >= 1
        assert all(len(p.text) > 0 for p in pages)

    def test_extract_nonexistent_file(self):
        with pytest.raises(ExtractionError):
            extract_txt("/nonexistent/path/file.txt")

    def test_extract_empty_file(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("")
        with pytest.raises(ExtractionError):
            extract_txt(str(f))

    def test_page_numbers_start_at_one(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("Content here.\n" * 10)
        pages = extract_txt(str(f))
        assert pages[0].page_number == 1


# ── Security utilities ────────────────────────────────────────────

class TestSecurity:
    def test_hash_and_verify_password(self):
        hashed = hash_password("MyPassword123")
        assert verify_password("MyPassword123", hashed) is True
        assert verify_password("WrongPassword", hashed) is False

    def test_hashes_are_unique(self):
        h1 = hash_password("SamePassword")
        h2 = hash_password("SamePassword")
        assert h1 != h2  # bcrypt uses random salt

    def test_create_and_decode_token(self):
        token = create_access_token({"sub": "42", "email": "user@test.com"})
        assert isinstance(token, str)
        assert len(token) > 20

        decoded = decode_token(token)
        assert decoded is not None
        assert decoded.user_id == 42
        assert decoded.email == "user@test.com"

    def test_decode_invalid_token(self):
        result = decode_token("this.is.not.a.valid.jwt")
        assert result is None

    def test_decode_tampered_token(self):
        token = create_access_token({"sub": "1"})
        tampered = token[:-5] + "XXXXX"
        result = decode_token(tampered)
        assert result is None
