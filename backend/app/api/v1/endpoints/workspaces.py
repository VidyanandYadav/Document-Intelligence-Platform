"""
Workspace endpoints.

POST   /api/v1/workspaces              — create a workspace
GET    /api/v1/workspaces              — list workspaces accessible to current user
GET    /api/v1/workspaces/{id}         — get a workspace
PATCH  /api/v1/workspaces/{id}         — update a workspace
DELETE /api/v1/workspaces/{id}         — delete a workspace
POST   /api/v1/workspaces/{id}/members — add a member
DELETE /api/v1/workspaces/{id}/members/{user_id} — remove a member
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.workspace import (
    WorkspaceCreate, WorkspaceUpdate, WorkspaceResponse,
    WorkspaceMemberCreate, WorkspaceMemberResponse,
)
from app.core.security import get_current_user

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


def _get_workspace_or_404(workspace_id: int, db: Session) -> Workspace:
    ws = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    return ws


def _check_workspace_access(workspace: Workspace, user: User, require_write: bool = False):
    """
    Raise 403 if the user cannot access the workspace.
    Access rules:
      - Admins can always access everything.
      - The workspace owner always has full access.
      - Public workspaces are readable by all authenticated users.
      - Members have the permission level recorded in WorkspaceMember.
    """
    if user.role == "admin":
        return
    if workspace.owner_id == user.id:
        return

    member = next((m for m in workspace.members if m.user_id == user.id), None)

    if workspace.is_public and not require_write:
        return  # anyone can read public workspaces

    if member is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if require_write and member.permission not in ("write", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Write access required")


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    workspace_in: WorkspaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new workspace owned by the current user."""
    ws = Workspace(
        name=workspace_in.name,
        description=workspace_in.description,
        is_public=workspace_in.is_public,
        owner_id=current_user.id,
    )
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return ws


@router.get("", response_model=List[WorkspaceResponse])
def list_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return workspaces the current user can access:
    their own + public ones + ones they are a member of.
    """
    if current_user.role == "admin":
        return db.query(Workspace).all()

    # Workspaces the user owns
    owned_ids = {ws.id for ws in db.query(Workspace).filter(Workspace.owner_id == current_user.id).all()}
    # Workspaces the user is a member of
    member_ids = {m.workspace_id for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()}
    # Public workspaces
    public_ids = {ws.id for ws in db.query(Workspace).filter(Workspace.is_public == True).all()}

    all_ids = owned_ids | member_ids | public_ids
    return db.query(Workspace).filter(Workspace.id.in_(all_ids)).all()


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user)
    return ws


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: int,
    workspace_in: WorkspaceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    if workspace_in.name is not None:
        ws.name = workspace_in.name
    if workspace_in.description is not None:
        ws.description = workspace_in.description
    if workspace_in.is_public is not None:
        ws.is_public = workspace_in.is_public

    db.commit()
    db.refresh(ws)
    return ws


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = _get_workspace_or_404(workspace_id, db)

    if current_user.role != "admin" and ws.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can delete this workspace")

    db.delete(ws)
    db.commit()


@router.post("/{workspace_id}/members", response_model=WorkspaceMemberResponse, status_code=status.HTTP_201_CREATED)
def add_member(
    workspace_id: int,
    member_in: WorkspaceMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    # Check the user to add exists
    target_user = db.query(User).filter(User.id == member_in.user_id).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Check not already a member
    existing = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == member_in.user_id,
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already a member")

    membership = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=member_in.user_id,
        permission=member_in.permission,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership


@router.delete("/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    workspace_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = _get_workspace_or_404(workspace_id, db)
    _check_workspace_access(ws, current_user, require_write=True)

    membership = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
    ).first()
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")

    db.delete(membership)
    db.commit()
