"""
API client for the EKIS Streamlit frontend.

All HTTP calls to the FastAPI backend go through this module.
Centralising API calls here means:
  - One place to update the base URL
  - Consistent error handling across all pages
  - Easy to swap to a different backend without touching page code
"""

import requests
import os
import streamlit as st
from typing import Optional

def _get_base_url() -> str:
    """Read backend URL from Streamlit secrets, env var, or default to localhost."""
    try:
        return st.secrets["EKIS_API_URL"]
    except Exception:
        return os.environ.get("EKIS_API_URL", "http://localhost:8000")

BASE_URL = _get_base_url()


def get_headers() -> dict:
    """Return auth headers using the token stored in session state."""
    token = st.session_state.get("token", "")
    return {"Authorization": f"Bearer {token}"} if token else {}


def handle_response(response: requests.Response):
    """
    Return JSON on success, show an error and return None on failure.
    Handles 401 (session expired) by clearing the session automatically.
    """
    if response.status_code == 401:
        st.session_state.clear()
        st.error("Session expired. Please log in again.")
        st.rerun()
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        st.error(f"Error {response.status_code}: {detail}")
        return None
    return response.json() if response.content else {}


# ------------------------------------------------------------------ #
#  Auth                                                                #
# ------------------------------------------------------------------ #

def login(email: str, password: str) -> Optional[dict]:
    r = requests.post(f"{BASE_URL}/api/v1/auth/login",
                      data={"username": email, "password": password})
    return handle_response(r)


def register(email: str, full_name: str, password: str, role: str = "viewer") -> Optional[dict]:
    r = requests.post(f"{BASE_URL}/api/v1/auth/register",
                      json={"email": email, "full_name": full_name,
                            "password": password, "role": role})
    return handle_response(r)


def get_current_user() -> Optional[dict]:
    r = requests.get(f"{BASE_URL}/api/v1/auth/me", headers=get_headers())
    return handle_response(r)


# ------------------------------------------------------------------ #
#  Workspaces                                                          #
# ------------------------------------------------------------------ #

def get_workspaces() -> list:
    r = requests.get(f"{BASE_URL}/api/v1/workspaces", headers=get_headers())
    result = handle_response(r)
    return result if isinstance(result, list) else []


def create_workspace(name: str, description: str = "", is_public: bool = False) -> Optional[dict]:
    r = requests.post(f"{BASE_URL}/api/v1/workspaces",
                      json={"name": name, "description": description, "is_public": is_public},
                      headers=get_headers())
    return handle_response(r)


def delete_workspace(workspace_id: int) -> bool:
    r = requests.delete(f"{BASE_URL}/api/v1/workspaces/{workspace_id}", headers=get_headers())
    return r.status_code == 204


# ------------------------------------------------------------------ #
#  Documents                                                           #
# ------------------------------------------------------------------ #

def get_documents(workspace_id: int) -> list:
    r = requests.get(f"{BASE_URL}/api/v1/documents",
                     params={"workspace_id": workspace_id},
                     headers=get_headers())
    result = handle_response(r)
    return result.get("documents", []) if result else []


def upload_document(workspace_id: int, file_bytes: bytes, filename: str) -> Optional[dict]:
    r = requests.post(
        f"{BASE_URL}/api/v1/documents/upload",
        data={"workspace_id": str(workspace_id)},
        files={"file": (filename, file_bytes)},
        headers=get_headers(),
    )
    return handle_response(r)


def delete_document(document_id: int) -> bool:
    r = requests.delete(f"{BASE_URL}/api/v1/documents/{document_id}", headers=get_headers())
    return r.status_code == 204


def get_document_summary(document_id: int, summary_type: str = "executive") -> Optional[dict]:
    r = requests.post(f"{BASE_URL}/api/v1/documents/{document_id}/summary",
                      json={"summary_type": summary_type},
                      headers=get_headers())
    return handle_response(r)


def compare_documents(workspace_id: int, document_ids: list, question: str) -> Optional[dict]:
    r = requests.post(f"{BASE_URL}/api/v1/workspaces/{workspace_id}/compare",
                      json={"document_ids": document_ids, "question": question},
                      headers=get_headers())
    return handle_response(r)


# ------------------------------------------------------------------ #
#  Conversations & Queries                                             #
# ------------------------------------------------------------------ #

def get_conversations(workspace_id: int) -> list:
    r = requests.get(f"{BASE_URL}/api/v1/conversations",
                     params={"workspace_id": workspace_id},
                     headers=get_headers())
    result = handle_response(r)
    return result if isinstance(result, list) else []


def get_conversation(conversation_id: int) -> Optional[dict]:
    r = requests.get(f"{BASE_URL}/api/v1/conversations/{conversation_id}",
                     headers=get_headers())
    return handle_response(r)


def delete_conversation(conversation_id: int) -> bool:
    r = requests.delete(f"{BASE_URL}/api/v1/conversations/{conversation_id}",
                        headers=get_headers())
    return r.status_code == 204


def query_documents(question: str, workspace_id: int,
                    conversation_id: Optional[int] = None, top_k: int = 5) -> Optional[dict]:
    payload = {"question": question, "workspace_id": workspace_id, "top_k": top_k}
    if conversation_id:
        payload["conversation_id"] = conversation_id
    r = requests.post(f"{BASE_URL}/api/v1/query", json=payload, headers=get_headers())
    return handle_response(r)


# ------------------------------------------------------------------ #
#  Health                                                              #
# ------------------------------------------------------------------ #

def check_health() -> dict:
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=3)
        return r.json()
    except Exception:
        return {"status": "unreachable"}
