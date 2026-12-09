"""
Text extraction service.

Handles three file types:
  - PDF  : PyMuPDF (fitz) — extracts text page-by-page, preserving page numbers
  - DOCX : python-docx    — extracts paragraphs and table cells
  - TXT  : built-in open() — reads the file directly

Each extractor returns a list of PageContent objects:
    [{"page": 1, "text": "..."}, {"page": 2, "text": "..."}, ...]

Page numbers are 1-based so they match what a human sees in a PDF viewer.
This is critical for citation accuracy later in the RAG pipeline.

Why PyMuPDF over pdfplumber or PyPDF2?
  PyMuPDF is the fastest pure-Python PDF library and handles complex layouts
  (multi-column, tables, embedded fonts) better than alternatives.
  It also exposes bounding box data needed for future OCR integration.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class PageContent:
    """Text content from a single page (or logical section for DOCX/TXT)."""
    page_number: int      # 1-based
    text: str             # raw extracted text
    char_count: int = 0   # filled in by clean_text()

    def __post_init__(self):
        self.char_count = len(self.text)


class ExtractionError(Exception):
    """Raised when a document cannot be extracted."""
    pass


# ------------------------------------------------------------------ #
#  PDF extraction                                                      #
# ------------------------------------------------------------------ #

def extract_pdf(file_path: str) -> List[PageContent]:
    """
    Extract text from a PDF file, one PageContent per page.

    Uses PyMuPDF (imported as fitz).
    get_text("text") extracts plain text in reading order.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ExtractionError("PyMuPDF is not installed. Run: pip install pymupdf")

    if not os.path.exists(file_path):
        raise ExtractionError(f"File not found: {file_path}")

    pages: List[PageContent] = []

    try:
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            # Skip completely blank pages
            cleaned = text.strip()
            if cleaned:
                pages.append(PageContent(
                    page_number=page_num + 1,  # convert 0-based to 1-based
                    text=cleaned,
                ))
        doc.close()
    except Exception as e:
        raise ExtractionError(f"Failed to extract PDF '{file_path}': {e}")

    if not pages:
        raise ExtractionError(f"No extractable text found in '{file_path}'. "
                               "The PDF may be scanned (image-only).")
    return pages


# ------------------------------------------------------------------ #
#  DOCX extraction                                                     #
# ------------------------------------------------------------------ #

def extract_docx(file_path: str) -> List[PageContent]:
    """
    Extract text from a DOCX file.

    DOCX files don't have hard page boundaries — the page breaks depend
    on font, margins, and printer settings. We use a logical page approach:
    group every DOCX_LINES_PER_PAGE lines into one "page" so we can still
    give approximate page citations.

    We extract:
      - Paragraphs (body text, headings)
      - Table cells (data in tables would otherwise be skipped)
    """
    try:
        from docx import Document
    except ImportError:
        raise ExtractionError("python-docx is not installed. Run: pip install python-docx")

    if not os.path.exists(file_path):
        raise ExtractionError(f"File not found: {file_path}")

    DOCX_LINES_PER_PAGE = 50  # approximate lines per logical page

    try:
        doc = Document(file_path)
        lines: List[str] = []

        # Extract paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                lines.append(text)

        # Extract table cells
        for table in doc.tables:
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    lines.append(" | ".join(row_texts))

    except Exception as e:
        raise ExtractionError(f"Failed to extract DOCX '{file_path}': {e}")

    if not lines:
        raise ExtractionError(f"No text found in DOCX '{file_path}'.")

    # Group lines into logical pages
    pages: List[PageContent] = []
    for i in range(0, len(lines), DOCX_LINES_PER_PAGE):
        page_lines = lines[i:i + DOCX_LINES_PER_PAGE]
        pages.append(PageContent(
            page_number=len(pages) + 1,
            text="\n".join(page_lines),
        ))

    return pages


# ------------------------------------------------------------------ #
#  TXT extraction                                                      #
# ------------------------------------------------------------------ #

def extract_txt(file_path: str) -> List[PageContent]:
    """
    Extract text from a plain text file.

    Groups every TXT_LINES_PER_PAGE lines into a logical page,
    consistent with DOCX handling.
    """
    if not os.path.exists(file_path):
        raise ExtractionError(f"File not found: {file_path}")

    TXT_LINES_PER_PAGE = 60

    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            all_lines = [line.rstrip() for line in f.readlines()]
    except Exception as e:
        raise ExtractionError(f"Failed to read TXT '{file_path}': {e}")

    # Remove leading/trailing blank lines
    non_empty_lines = [l for l in all_lines if l.strip()]

    if not non_empty_lines:
        raise ExtractionError(f"File '{file_path}' is empty.")

    pages: List[PageContent] = []
    for i in range(0, len(non_empty_lines), TXT_LINES_PER_PAGE):
        page_lines = non_empty_lines[i:i + TXT_LINES_PER_PAGE]
        pages.append(PageContent(
            page_number=len(pages) + 1,
            text="\n".join(page_lines),
        ))

    return pages


# ------------------------------------------------------------------ #
#  Text cleaning                                                       #
# ------------------------------------------------------------------ #

def clean_text(text: str) -> str:
    """
    Normalise extracted text before chunking.

    Operations:
    1. Collapse 3+ consecutive blank lines into 2 (remove excessive whitespace)
    2. Normalise Unicode whitespace characters to plain spaces
    3. Strip leading/trailing whitespace per line
    4. Remove lines that are only punctuation or numbers (page headers/footers)
    5. Collapse multiple spaces into one

    We intentionally keep:
    - Single blank lines (paragraph separators)
    - Hyphenated words (may be technical terms)
    - All alphanumeric content
    """
    if not text:
        return ""

    # Normalise Unicode whitespace
    text = text.replace("\u00a0", " ")   # non-breaking space
    text = text.replace("\t", " ")        # tabs to spaces

    # Process line by line
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        # Drop lines that are purely page numbers or decorative separators
        if re.match(r"^[\d\s\-_=.]+$", line) and len(line) < 10:
            continue
        # Collapse multiple spaces within a line
        line = re.sub(r" {2,}", " ", line)
        cleaned_lines.append(line)

    # Collapse 3+ consecutive blank lines into 2
    result = "\n".join(cleaned_lines)
    result = re.sub(r"\n{3,}", "\n\n", result)

    return result.strip()


# ------------------------------------------------------------------ #
#  Dispatcher                                                          #
# ------------------------------------------------------------------ #

def extract_document(file_path: str, file_type: str) -> List[PageContent]:
    """
    Route extraction to the correct handler based on file type.

    Returns a list of PageContent objects with cleaned text.
    Raises ExtractionError on any failure.
    """
    file_type = file_type.lower().strip(".")

    extractors = {
        "pdf":  extract_pdf,
        "docx": extract_docx,
        "txt":  extract_txt,
    }

    if file_type not in extractors:
        raise ExtractionError(
            f"Unsupported file type: '{file_type}'. Supported: {list(extractors.keys())}"
        )

    pages = extractors[file_type](file_path)

    # Clean text on every page
    cleaned_pages = []
    for page in pages:
        cleaned = clean_text(page.text)
        if cleaned:  # skip pages that become empty after cleaning
            cleaned_pages.append(PageContent(
                page_number=page.page_number,
                text=cleaned,
            ))

    return cleaned_pages


def get_document_metadata(file_path: str, file_type: str) -> dict:
    """
    Extract metadata (title, author, page count) from a document.
    Used to populate the Document DB record after upload.
    """
    metadata = {
        "page_count": None,
        "title": None,
        "author": None,
    }

    if file_type.lower() == "pdf":
        try:
            import fitz
            doc = fitz.open(file_path)
            metadata["page_count"] = len(doc)
            meta = doc.metadata
            if meta:
                metadata["title"] = meta.get("title") or None
                metadata["author"] = meta.get("author") or None
            doc.close()
        except Exception:
            pass

    elif file_type.lower() == "docx":
        try:
            from docx import Document
            doc = Document(file_path)
            props = doc.core_properties
            metadata["title"] = props.title or None
            metadata["author"] = props.author or None
            # Approximate page count from paragraph count
            para_count = len(doc.paragraphs)
            metadata["page_count"] = max(1, para_count // 25)
        except Exception:
            pass

    elif file_type.lower() == "txt":
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                line_count = sum(1 for _ in f)
            metadata["page_count"] = max(1, line_count // 60)
        except Exception:
            pass

    return metadata
