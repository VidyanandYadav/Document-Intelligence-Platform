"""
Document endpoints.

POST   /api/v1/documents/upload        — upload a file and immediately process it
GET    /api/v1/documents               — list documents in a workspace
GET    /api/v1/documents/{id}          — get document metadata
DELETE /api/v1/documents/{id}          — delete a document
GET    /api/v1/documents/{id}/chunks   — list a document's text chunks
POST   /api/v1/documents/{id}/reprocess — reprocess a failed document
"""

import os
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.schemas.document import DocumentResponse, DocumentListResponse, DocumentChunkResponse
from app.core.security import get_current_user
from app.core.config import settings
from app.services.document_processor import process_document
from app.services.vector_store import delete_document_vectors
from app.api.v1.endpoints.workspaces import _get_workspace_or_404, _check_workspace_access

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: int = Form(...),
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload a document to a workspace and process it immediately.

    Flow:
      1. Validate workspace access, file type, file size
      2. Save file to disk
      3. Create Document record (is_processed=False)
      4. Run extraction + chunking pipeline
      5. Return updated Document record (is_processed=True on success)

    Accepts: PDF, DOCX, TXT  |  Max: MAX_UPLOAD_SIZE_MB
    """
    # --- 1. Validate workspace access ---
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    # --- 2. Validate file type ---
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS_LIST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.ALLOWED_EXTENSIONS_LIST}",
        )

    # --- 3. Read and validate file size ---
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large ({size_mb:.1f} MB). Max: {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    # --- 4. Save to disk ---
    workspace_upload_dir = os.path.join(settings.UPLOAD_DIR, str(workspace_id))
    os.makedirs(workspace_upload_dir, exist_ok=True)

    # Prefix with user_id to prevent collisions between users
    safe_filename = f"{current_user.id}_{filename}"
    file_path = os.path.join(workspace_upload_dir, safe_filename)

    with open(file_path, "wb") as f:
        f.write(content)

    # --- 5. Create DB record ---
    doc = Document(
        filename=filename,
        file_path=file_path,
        file_type=ext,
        file_size_bytes=len(content),
        workspace_id=workspace_id,
        uploaded_by=current_user.id,
        is_processed=False,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # --- 6. Run processing pipeline ---
    result = process_document(doc.id, db)
    db.refresh(doc)

    if not result["success"]:
        # Document is saved but processing failed — return it with the error
        # The user can fix the file and use /reprocess
        return doc

    return doc


@router.get("", response_model=DocumentListResponse)
def list_documents(
    workspace_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all documents in a workspace the user has access to."""
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user)

    query = db.query(Document).filter(Document.workspace_id == workspace_id)
    total = query.count()
    documents = query.offset(skip).limit(limit).all()
    return {"total": total, "documents": documents}


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get metadata for a specific document."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user)
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a document, its chunks, and its file from disk.
    Vector store cleanup is added in Phase 5.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    # Remove vectors from ChromaDB
    delete_document_vectors(document_id)

    # Remove file from disk
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    # Remove DB record (chunks cascade-deleted by SQLAlchemy)
    db.delete(doc)
    db.commit()


@router.get("/{document_id}/chunks", response_model=List[DocumentChunkResponse])
def get_document_chunks(
    document_id: int,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return text chunks for a document.
    Useful for inspecting chunking quality and debugging.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user)

    if not doc.is_processed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document has not been processed yet.",
        )

    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
def reprocess_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Re-run extraction and chunking on a document that failed processing.
    Also useful after updating chunking parameters.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    process_document(doc.id, db)
    db.refresh(doc)
    return doc
