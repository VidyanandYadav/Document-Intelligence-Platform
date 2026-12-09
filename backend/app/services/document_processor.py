"""
Document processing pipeline.

Orchestrates the full flow from uploaded file to stored chunks:

  File on disk
      ↓
  extract_document()     → List[PageContent]      (extraction.py)
      ↓
  chunk_pages()          → List[TextChunk]         (chunking.py)
      ↓
  Store in DB            → document_chunks table
      ↓
  Mark document          → is_processed = True

The pipeline is called synchronously for now (Phase 3).
In a production system this would be a background task (Celery/FastAPI
BackgroundTasks) so the upload endpoint returns immediately while
processing happens in the background. We wire that in Phase 9.

Error handling:
  Any failure sets document.is_processed = False and stores the error
  message in document.processing_error. The document record is never
  deleted — the user can retry by re-uploading.
"""

import traceback
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.services.extraction import extract_document, get_document_metadata, ExtractionError
from app.services.chunking import chunk_pages, get_chunk_stats


def process_document(document_id: int, db: Session) -> dict:
    """
    Full processing pipeline for one document.

    Returns a summary dict:
      {
        "success": True/False,
        "document_id": int,
        "chunks_created": int,
        "pages": int,
        "stats": {...},
        "error": str or None
      }
    """
    # Load the document record
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        return {"success": False, "error": f"Document {document_id} not found"}

    try:
        # --- Step 1: Extract text ---
        pages = extract_document(doc.file_path, doc.file_type)

        # --- Step 2: Update document metadata from file ---
        metadata = get_document_metadata(doc.file_path, doc.file_type)
        if metadata["page_count"]:
            doc.page_count = metadata["page_count"]
        if metadata["title"] and not doc.title:
            doc.title = metadata["title"]
        if metadata["author"] and not doc.author:
            doc.author = metadata["author"]

        # --- Step 3: Chunk the extracted text ---
        chunks = chunk_pages(pages)

        if not chunks:
            raise ExtractionError("Chunking produced no chunks from the extracted text.")

        # --- Step 4: Delete any existing chunks (safe re-processing) ---
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()

        # --- Step 5: Store chunks in the database ---
        db_chunks = []
        for chunk in chunks:
            db_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                page_number=chunk.page_number,
                char_start=chunk.char_start,
                char_end=chunk.char_end,
                # vector_id will be filled in Phase 5 (embedding)
            )
            db_chunks.append(db_chunk)

        db.bulk_save_objects(db_chunks)

        # --- Step 6: Mark document as processed ---
        doc.is_processed = True
        doc.processing_error = None
        db.commit()

        stats = get_chunk_stats(chunks)

        return {
            "success": True,
            "document_id": document_id,
            "chunks_created": len(chunks),
            "pages": len(pages),
            "stats": stats,
            "error": None,
        }

    except ExtractionError as e:
        # Known extraction failure — record the error
        doc.is_processed = False
        doc.processing_error = str(e)
        db.commit()
        return {
            "success": False,
            "document_id": document_id,
            "chunks_created": 0,
            "error": str(e),
        }

    except Exception as e:
        # Unexpected failure — record full traceback for debugging
        error_msg = f"Unexpected error: {e}\n{traceback.format_exc()}"
        doc.is_processed = False
        doc.processing_error = error_msg[:1000]  # truncate for DB column size
        db.commit()
        return {
            "success": False,
            "document_id": document_id,
            "chunks_created": 0,
            "error": str(e),
        }
