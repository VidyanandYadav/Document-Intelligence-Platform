"""
Conversation and query endpoints.

POST /api/v1/conversations              — start a new conversation
GET  /api/v1/conversations              — list user's conversations
GET  /api/v1/conversations/{id}         — get conversation with messages
DELETE /api/v1/conversations/{id}       — delete a conversation

POST /api/v1/query                      — full RAG: semantic search + Gemini answer
POST /api/v1/documents/{id}/summary     — summarise a document
POST /api/v1/workspaces/{id}/compare    — compare documents in a workspace
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.models.conversation import Conversation, Message
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, ConversationDetailResponse,
    QueryRequest, QueryResponse,
)
from app.core.security import get_current_user
from app.api.v1.endpoints.workspaces import _get_workspace_or_404, _check_workspace_access
from app.services.search import search_across_documents
from app.services.gemini import (
    generate_rag_answer, generate_summary,
    compare_documents, answer_no_context,
)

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
    """List conversations belonging to the current user."""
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
#  Full RAG Query                                                      #
# ------------------------------------------------------------------ #

@router.post("/query", response_model=QueryResponse)
def query_documents(
    query_in: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Full RAG pipeline:
      1. Embed the question
      2. Retrieve top-k semantically relevant chunks from ChromaDB
      3. Load recent conversation history for follow-up context
      4. Call Gemini with context + history → grounded answer with citations
      5. Store both messages (user + assistant) with source metadata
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
        conv = Conversation(title=title, user_id=current_user.id, workspace_id=query_in.workspace_id)
        db.add(conv)
        db.flush()

    # --- Save user message ---
    user_msg = Message(conversation_id=conv.id, role="user", content=query_in.question)
    db.add(user_msg)
    db.flush()

    # --- Load recent conversation history for follow-up context ---
    recent_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at.desc())
        .limit(6)  # last 3 turns (user + assistant each)
        .all()
    )
    history = [
        {"role": m.role, "content": m.content}
        for m in reversed(recent_messages)
        if m.id != user_msg.id  # exclude the message we just added
    ]

    # --- Semantic search ---
    search_result = search_across_documents(
        query=query_in.question,
        workspace_id=query_in.workspace_id,
        db=db,
        top_k=query_in.top_k,
    )
    citations = search_result["citations"]
    context_chunks = search_result["context_chunks"]

    # --- Generate answer ---
    if context_chunks:
        answer = generate_rag_answer(
            question=query_in.question,
            context_chunks=context_chunks,
            conversation_history=history,
        )
    else:
        answer = answer_no_context(query_in.question)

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


# ------------------------------------------------------------------ #
#  Document Summary                                                    #
# ------------------------------------------------------------------ #

class SummaryRequest(BaseModel):
    summary_type: str = "general"  # general | executive | technical


@router.post("/documents/{document_id}/summary")
def summarise_document(
    document_id: int,
    request: SummaryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate an AI summary of a document.
    Uses the stored chunks rather than re-reading the file.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    ws = _get_workspace_or_404(doc.workspace_id, db)
    _check_workspace_access(ws, current_user)

    if not doc.is_processed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Document has not been processed yet.")

    # Collect all chunk text (up to 8000 chars to stay within Gemini's context)
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )
    full_text = "\n".join(c.content for c in chunks)[:8000]

    summary = generate_summary(full_text, doc.filename, request.summary_type)

    return {
        "document_id": document_id,
        "filename": doc.filename,
        "summary_type": request.summary_type,
        "summary": summary,
    }


# ------------------------------------------------------------------ #
#  Document Comparison                                                 #
# ------------------------------------------------------------------ #

class CompareRequest(BaseModel):
    document_ids: List[int]
    question: str = "Compare the main findings and methodologies of these documents."


@router.post("/workspaces/{workspace_id}/compare")
def compare_workspace_documents(
    workspace_id: int,
    request: CompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Compare two or more documents using Gemini.
    Extracts key content from each and asks Gemini to synthesise differences,
    similarities, and contradictions.
    """
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user)

    if len(request.document_ids) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Provide at least 2 document IDs to compare.")

    document_contexts = []
    for doc_id in request.document_ids:
        doc = db.query(Document).filter(
            Document.id == doc_id,
            Document.workspace_id == workspace_id,
        ).first()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"Document {doc_id} not found in this workspace.")
        if not doc.is_processed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail=f"Document '{doc.filename}' has not been processed yet.")

        chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == doc_id)
            .order_by(DocumentChunk.chunk_index)
            .all()
        )
        content = "\n".join(c.content for c in chunks)[:3000]
        document_contexts.append({"filename": doc.filename, "content": content})

    comparison = compare_documents(request.question, document_contexts)

    return {
        "workspace_id": workspace_id,
        "documents_compared": [dc["filename"] for dc in document_contexts],
        "question": request.question,
        "comparison": comparison,
    }
