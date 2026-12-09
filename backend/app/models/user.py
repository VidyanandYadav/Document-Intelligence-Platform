"""
User model.

Represents a registered user of the system.
Roles control what a user can do:
  - admin  : manage users, all workspaces, all documents
  - manager: create workspaces, upload documents, manage their own workspaces
  - viewer : read-only access to workspaces they are a member of
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String(255), unique=True, index=True, nullable=False)
    full_name     = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role          = Column(Enum("admin", "manager", "viewer"), default="viewer", nullable=False)
    is_active     = Column(Boolean, default=True, nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    # A user can own many workspaces
    owned_workspaces = relationship("Workspace", back_populates="owner", foreign_keys="Workspace.owner_id")
    # A user can have many conversation sessions
    conversations = relationship("Conversation", back_populates="user")
    # A user can be a member of many workspaces (via WorkspaceMember join table)
    workspace_memberships = relationship("WorkspaceMember", back_populates="user")

    def __repr__(self):
        return f"<User id={self.id} email={self.email} role={self.role}>"
