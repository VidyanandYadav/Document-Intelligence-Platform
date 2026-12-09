"""
Workspace and WorkspaceMember models.

A Workspace is a named collection of documents.
Example workspaces: "Q4 Research", "HR Policies", "Product Docs".

WorkspaceMember is a join table that links users to workspaces
and records what permission level they have in that workspace.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.db.database import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_public   = Column(Boolean, default=False, nullable=False)
    owner_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at  = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner       = relationship("User", back_populates="owned_workspaces", foreign_keys=[owner_id])
    documents   = relationship("Document", back_populates="workspace", cascade="all, delete-orphan")
    members     = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="workspace")

    def __repr__(self):
        return f"<Workspace id={self.id} name={self.name}>"


class WorkspaceMember(Base):
    """
    Join table: which users belong to which workspace, and with what permission.
    
    permission levels:
      - read  : can query documents and view conversations
      - write : can also upload and delete documents
      - admin : can also manage workspace members
    """
    __tablename__ = "workspace_members"

    id           = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=False)
    permission   = Column(Enum("read", "write", "admin"), default="read", nullable=False)
    added_at     = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    workspace = relationship("Workspace", back_populates="members")
    user      = relationship("User", back_populates="workspace_memberships")

    def __repr__(self):
        return f"<WorkspaceMember workspace={self.workspace_id} user={self.user_id} perm={self.permission}>"
