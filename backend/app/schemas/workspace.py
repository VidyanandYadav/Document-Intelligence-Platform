"""
Pydantic schemas for Workspace and WorkspaceMember.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class WorkspaceBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_public: bool = False


class WorkspaceCreate(WorkspaceBase):
    pass


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_public: Optional[bool] = None


class WorkspaceResponse(WorkspaceBase):
    id: int
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceMemberCreate(BaseModel):
    user_id: int
    permission: str = "read"


class WorkspaceMemberResponse(BaseModel):
    id: int
    workspace_id: int
    user_id: int
    permission: str
    added_at: datetime

    model_config = {"from_attributes": True}
