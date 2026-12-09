"""
API integration test script.
Tests all endpoints that don't require a database connection.
Run with: python scripts/test_api.py

Note: auth/register and auth/login require MySQL to be running.
This script tests:
  1. Health check (no DB needed)
  2. Schema validation — sending bad data and expecting 422
  3. Auth endpoints (requires DB — will show a helpful error if DB is not up)
  4. Protected endpoints without token (expects 401)
"""

import sys
import json
import httpx

BASE = "http://127.0.0.1:8000"

def ok(label, response, expected_status):
    status = "PASS" if response.status_code == expected_status else "FAIL"
    print(f"[{status}] {label}: HTTP {response.status_code} (expected {expected_status})")
    if status == "FAIL":
        print(f"       Response: {response.text[:200]}")
    return status == "PASS"

def run():
    passed = 0
    failed = 0

    with httpx.Client(base_url=BASE, timeout=10) as client:

        # 1. Health check
        r = client.get("/health")
        if ok("GET /health", r, 200): passed += 1
        else: failed += 1

        # 2. Root
        r = client.get("/")
        if ok("GET /", r, 200): passed += 1
        else: failed += 1

        # 3. Protected endpoint without token → 401
        r = client.get("/api/v1/users")
        if ok("GET /api/v1/users (no token) → 401", r, 401): passed += 1
        else: failed += 1

        # 4. Protected endpoint without token → 401
        r = client.get("/api/v1/workspaces")
        if ok("GET /api/v1/workspaces (no token) → 401", r, 401): passed += 1
        else: failed += 1

        # 5. Schema validation — register with bad email → 422
        r = client.post("/api/v1/auth/register", json={
            "email": "not-an-email",
            "full_name": "Test",
            "password": "password123"
        })
        if ok("POST /api/v1/auth/register (bad email) → 422", r, 422): passed += 1
        else: failed += 1

        # 6. Schema validation — register with short password → 422
        r = client.post("/api/v1/auth/register", json={
            "email": "test@example.com",
            "full_name": "Test",
            "password": "short"
        })
        if ok("POST /api/v1/auth/register (short password) → 422", r, 422): passed += 1
        else: failed += 1

        # 7. Register a real user (requires DB)
        # Use a timestamp-based email to avoid conflicts on re-runs
        import time
        test_email = f"admin_{int(time.time())}@ekis.dev"
        r = client.post("/api/v1/auth/register", json={
            "email": test_email,
            "full_name": "EKIS Admin",
            "password": "SecurePass123",
            "role": "admin"
        })
        reg_ok = ok("POST /api/v1/auth/register → 201", r, 201)
        if reg_ok:
            passed += 1
            user_data = r.json()
            print(f"       Created user: id={user_data['id']} email={user_data['email']}")
        else:
            failed += 1
            print(f"       (DB may not be running — skipping login tests)")

        # 8. Login
        if reg_ok:
            r = client.post("/api/v1/auth/login", data={
                "username": test_email,
                "password": "SecurePass123"
            })
            login_ok = ok("POST /api/v1/auth/login → 200", r, 200)
            if login_ok:
                passed += 1
                token = r.json()["access_token"]
                print(f"       Token received (first 40 chars): {token[:40]}...")
            else:
                failed += 1
                token = None

            # 9. Get current user with token
            if login_ok:
                r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
                if ok("GET /api/v1/auth/me (with token) → 200", r, 200): passed += 1
                else: failed += 1

                # 10. Create workspace
                r = client.post("/api/v1/workspaces",
                    json={"name": "Test Workspace", "description": "Phase 1 test", "is_public": False},
                    headers={"Authorization": f"Bearer {token}"}
                )
                ws_ok = ok("POST /api/v1/workspaces → 201", r, 201)
                if ws_ok:
                    passed += 1
                    ws_id = r.json()["id"]
                    print(f"       Workspace created: id={ws_id}")
                else:
                    failed += 1
                    ws_id = None

                # 11. List workspaces
                r = client.get("/api/v1/workspaces", headers={"Authorization": f"Bearer {token}"})
                if ok("GET /api/v1/workspaces (with token) → 200", r, 200): passed += 1
                else: failed += 1

                # 12. Query endpoint (placeholder)
                if ws_id:
                    r = client.post("/api/v1/query",
                        json={"question": "What is this document about?", "workspace_id": ws_id},
                        headers={"Authorization": f"Bearer {token}"}
                    )
                    if ok("POST /api/v1/query → 200", r, 200): passed += 1
                    else: failed += 1

        # Wrong login credentials → 401
        r = client.post("/api/v1/auth/login", data={
            "username": "nobody@ekis.dev",
            "password": "wrongpassword"
        })
        if ok("POST /api/v1/auth/login (wrong creds) → 401", r, 401): passed += 1
        else: failed += 1

    print(f"\n{'='*40}")
    print(f"Results: {passed} passed, {failed} failed")
    print("="*40)
    return failed == 0

if __name__ == "__main__":
    success = run()
    sys.exit(0 if success else 1)
