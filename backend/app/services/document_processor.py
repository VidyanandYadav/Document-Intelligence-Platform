"""
Document processing pipeline.

Orchestrates the full flow from uploaded file to stored chunks + vectors:

  File on disk
      ↓
  extract_document()     → List[PageContent]        (extraction.py)
      ↓
  chunk_pages()          → List[TextChunk]           (chunking.py)
      ↓
  Store in DB            → document_chunks table
      ↓
  embed_texts()          → List[List[float]]         (embeddings.py)
      ↓
  add_chunks()           → ChromaDB vector store     (vector_store.py)
      ↓
  Update vector_ids      → document_chunks.vector_id
      ↓
  Mark document          → is_processed = True

Error handling:
  Any failure sets document.is_processed = False and stores the error
  in document.processing_error so the user can diagnose the problem.
"""

import traceback
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.services.extraction import extract_document, get_document_metadata, ExtractionError
from app.services.chunking import chunk_pages, get_chunk_stats
from app.services.embeddings import embed_texts
from app.services.vector_store import add_chunks, delete_document_vectors, make_vector_id


def process_document(document_id: int, db: Session) -> dict:
    """
    Full processing pipeline for one document.

    Returns a summary dict with success status, chunk count, and stats.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        return {"success": False, "error": f"Document {document_id} not found"}

    try:
        # --- Step 1: Extract text from file ---
        pages = extract_document(doc.file_path, doc.file_type)

        # --- Step 2: Update metadata from file (title, author, page count) ---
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

        # --- Step 4: Remove old vectors from ChromaDB (safe re-processing) ---
        delete_document_vectors(document_id)

        # --- Step 5: Remove old DB chunks ---
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()
        db.flush()

        # --- Step 6: Store new chunks in MySQL ---
        db_chunks = []
        for chunk in chunks:
            db_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                page_number=chunk.page_number,
                char_start=chunk.char_start,
                char_end=chunk.char_end,
            )
            db_chunks.append(db_chunk)

        db.bulk_save_objects(db_chunks)
        db.flush()  # flush so we can query these rows below

        # --- Step 7: Generate embeddings for all chunks ---
        texts = [c.content for c in chunks]
        print(f"Embedding {len(texts)} chunks for document {document_id}...")
        embeddings = embed_texts(texts, show_progress=False)

        # --- Step 8: Store embeddings in ChromaDB ---
        chunk_dicts = [
            {
                "chunk_index": c.chunk_index,
                "content": c.content,
                "page_number": c.page_number,
            }
            for c in chunks
        ]
        vector_ids = add_chunks(
            document_id=document_id,
            workspace_id=doc.workspace_id,
            filename=doc.filename,
            chunks=chunk_dicts,
            embeddings=embeddings,
        )

        # --- Step 9: Write vector_ids back to MySQL chunk rows ---
        # Reload the freshly inserted chunks so we have their DB ids
        db_chunk_rows = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
            .all()
        )
        for db_chunk_row, vid in zip(db_chunk_rows, vector_ids):
            db_chunk_row.vector_id = vid

        # --- Step 10: Mark document as fully processed ---
        doc.is_processed = True
        doc.processing_error = None
        db.commit()

        stats = get_chunk_stats(chunks)
        print(f"Document {document_id} processed: {stats['count']} chunks, "
              f"{len(pages)} pages, embedded and indexed.")

        return {
            "success": True,
            "document_id": document_id,
            "chunks_created": len(chunks),
            "pages": len(pages),
            "stats": stats,
            "error": None,
        }

    except ExtractionError as e:
        doc.is_processed = False
        doc.processing_error = str(e)
        db.commit()
        return {"success": False, "document_id": document_id, "chunks_created": 0, "error": str(e)}

    except Exception as e:
        error_msg = f"Unexpected error: {e}\n{traceback.format_exc()}"
        doc.is_processed = False
        doc.processing_error = error_msg[:1000]
        db.commit()
        return {"success": False, "document_id": document_id, "chunks_created": 0, "error": str(e)}
