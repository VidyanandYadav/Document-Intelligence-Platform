"""
Tests for conversation and query endpoints.
"""

import io


def upload_txt(client, auth_headers, workspace_id, content="Machine learning uses neural networks."):
    resp = client.post(
        "/api/v1/documents/upload",
        data={"workspace_id": str(workspace_id)},
        files={"file": ("doc.txt", io.BytesIO(content.encode()), "text/plain")},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()


class TestConversations:
    def test_create_conversation(self, client, auth_headers, workspace):
        resp = client.post("/api/v1/conversations",
            json={"workspace_id": workspace["id"], "title": "My Conversation"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My Conversation"
        assert data["workspace_id"] == workspace["id"]

    def test_list_conversations(self, client, auth_headers, workspace):
        # Create two conversations
        for title in ["Conv 1", "Conv 2"]:
            client.post("/api/v1/conversations",
                json={"workspace_id": workspace["id"], "title": title},
                headers=auth_headers,
            )
        resp = client.get(
            f"/api/v1/conversations?workspace_id={workspace['id']}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_conversation_with_messages(self, client, auth_headers, workspace):
        # Create conversation
        conv = client.post("/api/v1/conversations",
            json={"workspace_id": workspace["id"]},
            headers=auth_headers,
        ).json()

        # Query it to generate messages
        client.post("/api/v1/query",
            json={"question": "What is ML?", "workspace_id": workspace["id"],
                  "conversation_id": conv["id"]},
            headers=auth_headers,
        )

        resp = client.get(f"/api/v1/conversations/{conv['id']}", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "messages" in data
        assert len(data["messages"]) == 2  # user + assistant
        roles = [m["role"] for m in data["messages"]]
        assert roles == ["user", "assistant"]

    def test_delete_conversation(self, client, auth_headers, workspace):
        conv = client.post("/api/v1/conversations",
            json={"workspace_id": workspace["id"]},
            headers=auth_headers,
        ).json()
        resp = client.delete(f"/api/v1/conversations/{conv['id']}", headers=auth_headers)
        assert resp.status_code == 204

    def test_cannot_access_other_users_conversation(self, client, auth_headers, workspace):
        # Create a second user
        client.post("/api/v1/auth/register", json={
            "email": "other@ekis.dev", "full_name": "Other",
            "password": "OtherPass123",
        })
        token2 = client.post("/api/v1/auth/login",
            data={"username": "other@ekis.dev", "password": "OtherPass123"}
        ).json()["access_token"]
        headers2 = {"Authorization": f"Bearer {token2}"}

        # User 1 creates a conversation
        conv = client.post("/api/v1/conversations",
            json={"workspace_id": workspace["id"]},
            headers=auth_headers,
        ).json()

        # User 2 tries to access it
        resp = client.get(f"/api/v1/conversations/{conv['id']}", headers=headers2)
        assert resp.status_code == 403


class TestQuery:
    def test_query_creates_conversation(self, client, auth_headers, workspace):
        upload_txt(client, auth_headers, workspace["id"])
        resp = client.post("/api/v1/query",
            json={"question": "What is machine learning?", "workspace_id": workspace["id"]},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert "conversation_id" in data
        assert "sources" in data
        assert data["conversation_id"] is not None

    def test_query_continues_conversation(self, client, auth_headers, workspace):
        upload_txt(client, auth_headers, workspace["id"])

        # First question
        r1 = client.post("/api/v1/query",
            json={"question": "What is ML?", "workspace_id": workspace["id"]},
            headers=auth_headers,
        ).json()
        conv_id = r1["conversation_id"]

        # Follow-up in same conversation
        r2 = client.post("/api/v1/query",
            json={"question": "Tell me more.", "workspace_id": workspace["id"],
                  "conversation_id": conv_id},
            headers=auth_headers,
        )
        assert r2.status_code == 200
        assert r2.json()["conversation_id"] == conv_id

    def test_query_no_context_graceful(self, client, auth_headers, workspace):
        # Empty workspace — no documents
        resp = client.post("/api/v1/query",
            json={"question": "What is the GDP of France?",
                  "workspace_id": workspace["id"]},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        answer = resp.json()["answer"].lower()
        # Should return a graceful fallback, not crash
        assert any(phrase in answer for phrase in [
            "not available", "not found", "could not find", "no relevant"
        ])

    def test_query_invalid_workspace(self, client, auth_headers):
        resp = client.post("/api/v1/query",
            json={"question": "Test?", "workspace_id": 99999},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_query_requires_auth(self, client, workspace):
        resp = client.post("/api/v1/query",
            json={"question": "Test?", "workspace_id": workspace["id"]},
        )
        assert resp.status_code == 401
