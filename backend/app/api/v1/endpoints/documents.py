"""
Document endpoints.

POST   /api/v1/documents/upload        — upload a file to a workspace
GET    /api/v1/documents               — list documents in a workspace
GET    /api/v1/documents/{id}          — get document metadata
DELETE /api/v1/documents/{id}          — delete a document
GET    /api/v1/documents/{id}/chunks   — list a document's text chunks (for debugging)

Note: The actual text extraction and embedding happen asynchronously
after upload. For now the endpoint saves the file and queues processing.
Processing service is wired in Phase 3-5.
"""

import os
import shutil
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.models.workspace import Workspace
from app.schemas.document import DocumentResponse, DocumentListResponse, DocumentChunkResponse
from app.core.security import get_current_user
from app.core.config import settings
from app.api.v1.endpoints.workspaces import _get_workspace_or_404, _check_workspace_access

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload a document to a workspace.

    Accepts: PDF, DOCX, TXT
    Max size: configured in MAX_UPLOAD_SIZE_MB

    After saving the file, marks the document as not-yet-processed.
    Text extraction and embedding (Phase 3-5) will process it next.
    """
    # --- Validate workspace access ---
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    # --- Validate file type ---
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS_LIST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.ALLOWED_EXTENSIONS_LIST}",
        )

    # --- Validate file size ---
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large ({size_mb:.1f} MB). Max allowed: {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    # --- Save to disk ---
    # Store under uploads/<workspace_id>/<filename>
    workspace_upload_dir = os.path.join(settings.UPLOAD_DIR, str(workspace_id))
    os.makedirs(workspace_upload_dir, exist_ok=True)

    # Avoid filename collisions by prepending the user ID
    safe_filename = f"{current_user.id}_{filename}"
    file_path = os.path.join(workspace_upload_dir, safe_filename)

    with open(file_path, "wb") as f:
        f.write(content)

    # --- Create DB record ---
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
    return doc


@router.get("", response_model=DocumentListResponse)
def list_documents(
    workspace_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all documents in a workspace the user can access."""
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
    Delete a document.
    - Removes the file from disk
    - Removes all chunks from the database
    - The vector store cleanup happens in the document service (Phase 5)
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    # Delete file from disk
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    # Delete DB record (chunks are cascade-deleted)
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
    Return the text chunks for a document.
    Useful for debugging chunking quality.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user)

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return chunks
