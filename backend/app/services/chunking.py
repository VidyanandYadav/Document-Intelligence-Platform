"""
Text chunking service.

Why chunk?
  Embedding models have a token limit (typically 256-512 tokens).
  LLMs have context window limits.
  A single PDF page can be 3,000+ characters — too large for one embedding.
  We split each page's text into smaller overlapping chunks so:
    1. Each chunk fits within the embedding model's token limit
    2. Overlap preserves context across chunk boundaries (a sentence
       split across two chunks is still represented in both)
    3. Each chunk remembers its source page for citation

Chunking strategy:
  - Target chunk size: CHUNK_SIZE characters (configurable, default 500)
  - Overlap: CHUNK_OVERLAP characters (default 50)
  - Split on sentence boundaries where possible, never mid-word
  - Each chunk carries: document_id, chunk_index, page_number,
    char_start, char_end

Example with CHUNK_SIZE=20, OVERLAP=5:
  Text:  "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
  Chunks: "ABCDEFGHIJKLMNOPQRST"  (0-19)
           "NOPQRSTUVWXYZ..."    (15-26)  ← 5-char overlap
"""

from dataclasses import dataclass
from typing import List
from app.services.extraction import PageContent
from app.core.config import settings


@dataclass
class TextChunk:
    """A single chunk ready to be stored in document_chunks and embedded."""
    chunk_index: int       # 0-based position in the document
    content: str           # the actual text
    page_number: int       # source page (1-based)
    char_start: int        # character offset in the full document text
    char_end: int


def _split_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences using simple punctuation rules.

    We don't use NLTK here to keep dependencies minimal.
    The rule: split after '. ', '! ', '? ' followed by a capital letter.
    This handles most English prose without over-splitting on abbreviations
    like "Dr. Smith" (which has no capital after the dot).
    """
    import re
    # Insert a marker at sentence boundaries
    text = re.sub(r'([.!?])\s+([A-Z])', r'\1<SPLIT>\2', text)
    sentences = text.split('<SPLIT>')
    return [s.strip() for s in sentences if s.strip()]


def chunk_pages(
    pages: List[PageContent],
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> List[TextChunk]:
    """
    Convert a list of PageContent objects into TextChunk objects.

    Algorithm:
      1. Build a full-document string with page boundary markers
      2. Walk through the text, cutting chunks of `chunk_size` characters
      3. Try to end each chunk at a sentence boundary (within 100 chars of the target)
      4. The next chunk starts `chunk_overlap` characters before the previous end
      5. Track which page each chunk character came from for citation
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    if not pages:
        return []

    # Build a page-index map: character position → page number
    # This lets us look up the page for any character offset
    full_text_parts: List[str] = []
    page_map: List[tuple] = []  # (start_char, end_char, page_number)
    offset = 0

    for page in pages:
        start = offset
        full_text_parts.append(page.text)
        offset += len(page.text) + 1  # +1 for the newline separator
        page_map.append((start, offset - 1, page.page_number))

    full_text = "\n".join(p.text for p in pages)

    def get_page_for_char(char_pos: int) -> int:
        """Return the page number for a given character position."""
        for start, end, page_num in page_map:
            if start <= char_pos <= end:
                return page_num
        return pages[-1].page_number  # fallback to last page

    # Walk through full_text cutting chunks
    chunks: List[TextChunk] = []
    start = 0
    total_len = len(full_text)

    while start < total_len:
        # Stop if remaining text is shorter than a minimum chunk size
        if len(full_text) - start < 20:
            # Grab the rest as one final chunk if there's anything left
            remaining = full_text[start:].strip()
            if remaining and (not chunks or chunks[-1].content != remaining):
                chunks.append(TextChunk(
                    chunk_index=len(chunks),
                    content=remaining,
                    page_number=get_page_for_char(start),
                    char_start=start,
                    char_end=total_len,
                ))
            break

        end = min(start + chunk_size, total_len)

        # Try to end at a sentence boundary within ±100 chars of target end
        if end < total_len:
            # Look for a sentence boundary near the target end
            search_start = max(start, end - 100)
            search_text = full_text[search_start:min(end + 100, total_len)]

            # Find the last sentence-ending punctuation in the search window
            best_break = -1
            for i, char in enumerate(search_text):
                if char in '.!?' and (i + 1 >= len(search_text) or search_text[i + 1] in ' \n'):
                    candidate = search_start + i + 1
                    if candidate > start:
                        best_break = candidate

            if best_break != -1:
                end = best_break

        chunk_text = full_text[start:end].strip()

        if chunk_text:
            page_num = get_page_for_char(start)
            chunks.append(TextChunk(
                chunk_index=len(chunks),
                content=chunk_text,
                page_number=page_num,
                char_start=start,
                char_end=end,
            ))

        # Next chunk starts with overlap
        next_start = end - chunk_overlap
        # Ensure we always make forward progress
        if next_start <= start:
            next_start = start + 1
        start = next_start

    return chunks


def get_chunk_stats(chunks: List[TextChunk]) -> dict:
    """
    Return summary statistics about a set of chunks.
    Useful for debugging and monitoring chunking quality.
    """
    if not chunks:
        return {"count": 0}

    sizes = [len(c.content) for c in chunks]
    pages = list({c.page_number for c in chunks})

    return {
        "count": len(chunks),
        "pages_covered": sorted(pages),
        "avg_chunk_size": sum(sizes) // len(sizes),
        "min_chunk_size": min(sizes),
        "max_chunk_size": max(sizes),
        "total_chars": sum(sizes),
    }
