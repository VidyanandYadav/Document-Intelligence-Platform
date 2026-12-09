"""
Pydantic schemas for Conversation, Message, and Query.
"""

from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[Any]  # JSON list of citations
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    workspace_id: int
    title: Optional[str] = None


class ConversationResponse(BaseModel):
    id: int
    title: Optional[str]
    user_id: int
    workspace_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse] = []


# --- Query (the main RAG interaction) ---

class QueryRequest(BaseModel):
    """
    Sent by the frontend when a user asks a question.
    """
    question: str
    workspace_id: int
    conversation_id: Optional[int] = None   # None = start a new conversation
    top_k: int = 5                           # how many chunks to retrieve


class SourceCitation(BaseModel):
    """
    One source document cited in an AI answer.
    """
    document_id: int
    filename: str
    page_number: Optional[int]
    chunk_index: int
    relevance_score: float
    excerpt: str    # short snippet from the chunk


class QueryResponse(BaseModel):
    """
    Returned after a RAG query.
    """
    answer: str
    conversation_id: int
    message_id: int
    sources: List[SourceCitation]
    total_chunks_searched: int
