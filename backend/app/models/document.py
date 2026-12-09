"""
Document and DocumentChunk models.

Document: metadata about an uploaded file (name, type, page count, etc.)
DocumentChunk: a piece of the document's text used for embedding and retrieval.

Why chunks?
  LLMs and embedding models have token limits. A 50-page PDF cannot be fed
  in one shot. We split it into overlapping chunks (~500 tokens each),
  embed each chunk as a vector, and store the vectors in ChromaDB.
  At query time we retrieve the most relevant chunks and pass only those
  to the LLM — this is the RAG (Retrieval-Augmented Generation) pattern.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship

from app.db.database import Base


class Document(Base):
    __tablename__ = "documents"

    id              = Column(Integer, primary_key=True, index=True)
    filename        = Column(String(255), nullable=False)       # original uploaded filename
    file_path       = Column(String(500), nullable=False)       # path on disk
    file_type       = Column(Enum("pdf", "docx", "txt"), nullable=False)
    file_size_bytes = Column(Integer, nullable=True)
    page_count      = Column(Integer, nullable=True)
    title           = Column(String(500), nullable=True)        # extracted or user-provided title
    author          = Column(String(255), nullable=True)
    is_processed    = Column(Boolean, default=False, nullable=False)  # True after chunking+embedding
    processing_error= Column(Text, nullable=True)               # error message if processing failed
    workspace_id    = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    uploaded_by     = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at      = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    workspace   = relationship("Workspace", back_populates="documents")
    uploader    = relationship("User", foreign_keys=[uploaded_by])
    chunks      = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document id={self.id} filename={self.filename} processed={self.is_processed}>"


class DocumentChunk(Base):
    """
    A single text chunk extracted from a document.

    Each chunk stores:
    - The raw text content
    - Which page(s) it came from (for citation)
    - Its position in the document (chunk_index)
    - The ChromaDB vector ID so we can link search results back to this row
    """
    __tablename__ = "document_chunks"

    id            = Column(Integer, primary_key=True, index=True)
    document_id   = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index   = Column(Integer, nullable=False)   # 0-based position in the document
    content       = Column(Text, nullable=False)       # the actual text
    page_number   = Column(Integer, nullable=True)     # page this chunk starts on
    char_start    = Column(Integer, nullable=True)     # character offset in the full text
    char_end      = Column(Integer, nullable=True)
    vector_id     = Column(String(100), nullable=True) # ID in ChromaDB collection
    created_at    = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    document = relationship("Document", back_populates="chunks")

    def __repr__(self):
        return f"<DocumentChunk doc={self.document_id} index={self.chunk_index} page={self.page_number}>"
