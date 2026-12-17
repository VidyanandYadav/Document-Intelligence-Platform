"""
Tests for document upload and management endpoints.
"""

import io
import os
import pytest


def make_txt_file(content: str = "This is a test document about machine learning.") -> tuple:
    """Create an in-memory TXT file for upload."""
    return ("test_doc.txt", io.BytesIO(content.encode()), "text/plain")


def make_pdf_bytes() -> bytes:
    """Minimal valid PDF bytes."""
    return b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\nxref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n0000000058 00000 n\n0000000115 00000 n\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"


class TestDocumentUpload:
    def test_upload_txt(self, client, auth_headers, workspace):
        name, content, mime = make_txt_file()
        resp = client.post(
            "/api/v1/documents/upload",
            data={"workspace_id": str(workspace["id"])},
            files={"file": (name, content, mime)},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["filename"] == "test_doc.txt"
        assert data["file_type"] == "txt"
        assert data["workspace_id"] == workspace["id"]
        assert "id" in data

    def test_upload_rejected_file_type(self, client, auth_headers, workspace):
        resp = client.post(
            "/api/v1/documents/upload",
            data={"workspace_id": str(workspace["id"])},
            files={"file": ("virus.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
            headers=auth_headers,
        )
        assert resp.status_code == 400
        assert "not allowed" in resp.json()["detail"].lower()

    def test_upload_requires_auth(self, client, workspace):
        name, content, mime = make_txt_file()
        resp = client.post(
            "/api/v1/documents/upload",
            data={"workspace_id": str(workspace["id"])},
            files={"file": (name, content, mime)},
        )
        assert resp.status_code == 401

    def test_upload_invalid_workspace(self, client, auth_headers):
        name, content, mime = make_txt_file()
        resp = client.post(
            "/api/v1/documents/upload",
            data={"workspace_id": "99999"},
            files={"file": (name, content, mime)},
            headers=auth_headers,
        )
        assert resp.status_code == 404


class TestDocumentManagement:
    def _upload(self, client, auth_headers, workspace_id):
        name, content, mime = make_txt_file()
        resp = client.post(
            "/api/v1/documents/upload",
            data={"workspace_id": str(workspace_id)},
            files={"file": (name, content, mime)},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        return resp.json()

    def test_list_documents(self, client, auth_headers, workspace):
        self._upload(client, auth_headers, workspace["id"])
        resp = client.get(
            f"/api/v1/documents?workspace_id={workspace['id']}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "documents" in data
        assert data["total"] >= 1

    def test_get_document(self, client, auth_headers, workspace):
        doc = self._upload(client, auth_headers, workspace["id"])
        resp = client.get(f"/api/v1/documents/{doc['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == doc["id"]

    def test_get_document_not_found(self, client, auth_headers):
        resp = client.get("/api/v1/documents/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_delete_document(self, client, auth_headers, workspace):
        doc = self._upload(client, auth_headers, workspace["id"])
        resp = client.delete(f"/api/v1/documents/{doc['id']}", headers=auth_headers)
        assert resp.status_code == 204
        # Verify gone
        resp2 = client.get(f"/api/v1/documents/{doc['id']}", headers=auth_headers)
        assert resp2.status_code == 404

    def test_multiple_uploads(self, client, auth_headers, workspace):
        for i in range(3):
            name, content, mime = make_txt_file(f"Document number {i} about topic {i}.")
            resp = client.post(
                "/api/v1/documents/upload",
                data={"workspace_id": str(workspace["id"])},
                files={"file": (f"doc_{i}.txt", content, mime)},
                headers=auth_headers,
            )
            assert resp.status_code == 201

        resp = client.get(
            f"/api/v1/documents?workspace_id={workspace['id']}",
            headers=auth_headers,
        )
        assert resp.json()["total"] == 3
