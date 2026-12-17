"""
Tests for workspace endpoints.
"""


class TestWorkspaces:
    def test_create_workspace(self, client, auth_headers):
        resp = client.post("/api/v1/workspaces",
            json={"name": "My Research", "description": "PhD papers", "is_public": False},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "My Research"
        assert data["description"] == "PhD papers"
        assert data["is_public"] is False
        assert "id" in data

    def test_list_workspaces(self, client, auth_headers, workspace):
        resp = client.get("/api/v1/workspaces", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        names = [ws["name"] for ws in data]
        assert "Test Workspace" in names

    def test_get_workspace(self, client, auth_headers, workspace):
        resp = client.get(f"/api/v1/workspaces/{workspace['id']}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == workspace["id"]

    def test_get_workspace_not_found(self, client, auth_headers):
        resp = client.get("/api/v1/workspaces/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_update_workspace(self, client, auth_headers, workspace):
        resp = client.patch(f"/api/v1/workspaces/{workspace['id']}",
            json={"name": "Updated Name", "is_public": True},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Updated Name"
        assert data["is_public"] is True

    def test_delete_workspace(self, client, auth_headers, workspace):
        resp = client.delete(f"/api/v1/workspaces/{workspace['id']}", headers=auth_headers)
        assert resp.status_code == 204
        # Verify it's gone
        resp2 = client.get(f"/api/v1/workspaces/{workspace['id']}", headers=auth_headers)
        assert resp2.status_code == 404

    def test_create_workspace_requires_auth(self, client):
        resp = client.post("/api/v1/workspaces",
            json={"name": "Unauthorised"},
        )
        assert resp.status_code == 401

    def test_add_member(self, client, auth_headers, workspace):
        # Register a second user
        resp = client.post("/api/v1/auth/register", json={
            "email": "member@ekis.dev",
            "full_name": "Member User",
            "password": "MemberPass123",
            "role": "viewer",
        })
        assert resp.status_code == 201
        member_id = resp.json()["id"]

        # Add as member
        resp = client.post(
            f"/api/v1/workspaces/{workspace['id']}/members",
            json={"user_id": member_id, "permission": "read"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["permission"] == "read"

    def test_add_nonexistent_member(self, client, auth_headers, workspace):
        resp = client.post(
            f"/api/v1/workspaces/{workspace['id']}/members",
            json={"user_id": 99999, "permission": "read"},
            headers=auth_headers,
        )
        assert resp.status_code == 404
