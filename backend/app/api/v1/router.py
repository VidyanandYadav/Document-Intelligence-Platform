"""
Assembles all v1 endpoint routers into one router
that main.py mounts at /api/v1.
"""

from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, workspaces, documents, conversations

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(workspaces.router)
api_router.include_router(documents.router)
api_router.include_router(conversations.router)
