"""
Conversation and Message models.

Conversation: a named session where a user asks questions.
Message: a single turn — either a user question or an AI answer.

Why store conversations?
  - Users can review past Q&A
  - The AI can use recent message history as context for follow-up questions
  - Admins can audit AI responses

Each AI message stores the source citations (which document chunks
were retrieved to generate the answer) as JSON.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship

from app.db.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id           = Column(Integer, primary_key=True, index=True)
    title        = Column(String(255), nullable=True)   # auto-generated from first question
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=False)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    created_at   = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at   = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user      = relationship("User", back_populates="conversations")
    workspace = relationship("Workspace", back_populates="conversations")
    messages  = relationship("Message", back_populates="conversation",
                             cascade="all, delete-orphan",
                             order_by="Message.created_at")

    def __repr__(self):
        return f"<Conversation id={self.id} user={self.user_id}>"


class Message(Base):
    """
    A single message in a conversation.

    role:
      - 'user' : the question typed by the user
      - 'assistant' : the AI-generated answer

    sources (JSON): list of citations for assistant messages.
    Example:
      [
        {"document_id": 3, "filename": "policy.pdf", "page": 4, "chunk_index": 12},
        {"document_id": 7, "filename": "report.pdf", "page": 11, "chunk_index": 34}
      ]
    """
    __tablename__ = "messages"

    id              = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role            = Column(Enum("user", "assistant"), nullable=False)
    content         = Column(Text, nullable=False)
    sources         = Column(JSON, nullable=True)   # citations for assistant messages
    created_at      = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message id={self.id} role={self.role} conv={self.conversation_id}>"
