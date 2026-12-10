"""
Conversation and query endpoints.

POST /api/v1/conversations              — start a new conversation
GET  /api/v1/conversations              — list user's conversations
GET  /api/v1/conversations/{id}         — get conversation with messages
DELETE /api/v1/conversations/{id}       — delete a conversation

POST /api/v1/query                      — ask a question (semantic search + RAG)
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, ConversationDetailResponse,
    QueryRequest, QueryResponse,
)
from app.core.security import get_current_user
from app.api.v1.endpoints.workspaces import _get_workspace_or_404, _check_workspace_access
from app.services.search import search_across_documents

router = APIRouter(tags=["Conversations & Queries"])


# ------------------------------------------------------------------ #
#  Conversations                                                       #
# ------------------------------------------------------------------ #

@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    conv_in: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Start a new conversation in a workspace."""
    ws = _get_workspace_or_404(conv_in.workspace_id, db)
    _check_workspace_access(ws, current_user)

    conv = Conversation(
        title=conv_in.title,
        user_id=current_user.id,
        workspace_id=conv_in.workspace_id,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.get("/conversations", response_model=List[ConversationResponse])
def list_conversations(
    workspace_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List conversations belonging to the current user, optionally filtered by workspace."""
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if workspace_id:
        query = query.filter(Conversation.workspace_id == workspace_id)
    return query.order_by(Conversation.updated_at.desc()).all()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a conversation and all its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    if conv.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return conv


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a conversation and all its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    if conv.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    db.delete(conv)
    db.commit()


# ------------------------------------------------------------------ #
#  Query — Semantic Search + RAG                                      #
# ------------------------------------------------------------------ #

@router.post("/query", response_model=QueryResponse)
def query_documents(
    query_in: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Ask a question across documents in a workspace.

    Current behaviour (Phase 4):
      1. Embed the question
      2. Retrieve top-k semantically relevant chunks from ChromaDB
      3. Return search results with source citations
      4. Answer is a formatted summary of retrieved chunks

    Phase 6 will replace step 4 with a Gemini LLM call.
    """
    ws = _get_workspace_or_404(query_in.workspace_id, db)
    _check_workspace_access(ws, current_user)

    # --- Create or retrieve conversation ---
    if query_in.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == query_in.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        if conv.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    else:
        title = query_in.question[:80] + ("..." if len(query_in.question) > 80 else "")
        conv = Conversation(
            title=title,
            user_id=current_user.id,
            workspace_id=query_in.workspace_id,
        )
        db.add(conv)
        db.flush()

    # --- Save user message ---
    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=query_in.question,
    )
    db.add(user_msg)
    db.flush()

    # --- Semantic search ---
    search_result = search_across_documents(
        query=query_in.question,
        workspace_id=query_in.workspace_id,
        db=db,
        top_k=query_in.top_k,
    )

    citations = search_result["citations"]
    context_chunks = search_result["context_chunks"]

    # --- Build answer from retrieved context (Gemini replaces this in Phase 6) ---
    if context_chunks:
        answer = (
            f"Based on {len(citations)} relevant sections found in your documents:\n\n"
            + "\n\n---\n\n".join(context_chunks[:3])  # show top 3 in answer
        )
    else:
        answer = (
            "No relevant content found in the uploaded documents for your question. "
            "Please ensure relevant documents have been uploaded and processed."
        )

    # --- Save assistant message with citations ---
    sources_json = [
        {
            "document_id": c.document_id,
            "filename": c.filename,
            "page_number": c.page_number,
            "chunk_index": c.chunk_index,
            "relevance_score": c.relevance_score,
        }
        for c in citations
    ]

    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=answer,
        sources=sources_json,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return QueryResponse(
        answer=answer,
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        sources=citations,
        total_chunks_searched=search_result["total_searched"],
    )
