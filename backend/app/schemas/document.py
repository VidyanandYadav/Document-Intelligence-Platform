"""
Pydantic schemas for Document and DocumentChunk.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size_bytes: Optional[int]
    page_count: Optional[int]
    title: Optional[str]
    author: Optional[str]
    is_processed: bool
    processing_error: Optional[str]
    workspace_id: int
    uploaded_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None


class DocumentChunkResponse(BaseModel):
    id: int
    document_id: int
    chunk_index: int
    content: str
    page_number: Optional[int]
    char_start: Optional[int]
    char_end: Optional[int]

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    total: int
    documents: List[DocumentResponse]
