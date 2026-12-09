"""
Conversation and query endpoints.

POST /api/v1/conversations              — start a new conversation
GET  /api/v1/conversations              — list user's conversations
GET  /api/v1/conversations/{id}         — get conversation with messages
DELETE /api/v1/conversations/{id}       — delete a conversation

POST /api/v1/query                      — ask a question (RAG pipeline entry point)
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
#  Query (RAG pipeline entry point)                                   #
# ------------------------------------------------------------------ #

@router.post("/query", response_model=QueryResponse)
def query_documents(
    query_in: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Ask a question across documents in a workspace.

    This is the main RAG endpoint. It will:
      1. Retrieve relevant document chunks via semantic search
      2. Build a prompt with the retrieved context
      3. Call the Gemini API for an answer
      4. Return the answer with source citations

    The full RAG pipeline is wired in Phases 6-9.
    For now it returns a placeholder response so the endpoint
    is testable immediately.
    """
    ws = _get_workspace_or_404(query_in.workspace_id, db)
    _check_workspace_access(ws, current_user)

    # Create or retrieve conversation
    if query_in.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == query_in.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        if conv.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    else:
        # Auto-create a conversation titled from the first question
        title = query_in.question[:80] + ("..." if len(query_in.question) > 80 else "")
        conv = Conversation(
            title=title,
            user_id=current_user.id,
            workspace_id=query_in.workspace_id,
        )
        db.add(conv)
        db.flush()  # get conv.id without committing

    # Save the user's question as a message
    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=query_in.question,
    )
    db.add(user_msg)

    # --- Placeholder answer (replaced in Phase 8-9 with real RAG) ---
    placeholder_answer = (
        "The RAG pipeline will be connected in Phase 8. "
        "Your question has been recorded and the conversation is ready."
    )

    # Save the assistant's answer
    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=placeholder_answer,
        sources=[],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return QueryResponse(
        answer=placeholder_answer,
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        sources=[],
        total_chunks_searched=0,
    )
