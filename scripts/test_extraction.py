"""
Phase 3 extraction and chunking tests.

Tests two things:
  1. Unit tests — extraction and chunking in isolation (no server needed)
  2. Integration tests — upload via API, verify chunks stored in DB
"""

import sys
import os
import httpx
import time

sys.path.insert(0, r"C:\Projects\ekis\backend")
os.chdir(r"C:\Projects\ekis")

BASE = "http://127.0.0.1:8000"
TEST_FILES = r"C:\Projects\ekis\data\test_files"

passed = 0
failed = 0

def ok(label, condition, detail=""):
    global passed, failed
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    if not condition and detail:
        print(f"       {detail}")
    if condition:
        passed += 1
    else:
        failed += 1
    return condition


# ================================================================== #
#  PART 1: Unit tests — no server or DB needed                        #
# ================================================================== #

print("\n=== PART 1: Unit Tests (extraction + chunking) ===\n")

# --- TXT extraction ---
from app.services.extraction import extract_txt, extract_docx, clean_text, extract_document

txt_path = os.path.join(TEST_FILES, "transformer_paper.txt")
pages = extract_txt(txt_path)
ok("TXT extraction returns pages", len(pages) > 0, f"got {len(pages)} pages")
ok("TXT pages have text", all(len(p.text) > 10 for p in pages))
ok("TXT page numbers are 1-based", pages[0].page_number == 1)
print(f"       Pages extracted: {len(pages)}, total chars: {sum(len(p.text) for p in pages)}")

# --- DOCX extraction ---
docx_path = os.path.join(TEST_FILES, "ai_policy.docx")
pages_docx = extract_docx(docx_path)
ok("DOCX extraction returns pages", len(pages_docx) > 0, f"got {len(pages_docx)} pages")
ok("DOCX contains table content", any("EKIS" in p.text for p in pages_docx), "EKIS not found in DOCX")
print(f"       Pages extracted: {len(pages_docx)}, total chars: {sum(len(p.text) for p in pages_docx)}")

# --- clean_text ---
dirty = "Hello   World\n\n\n\n\nThis  is   a   test.\n1\n2\n"
cleaned = clean_text(dirty)
ok("clean_text collapses blank lines", cleaned.count("\n\n\n") == 0)
ok("clean_text collapses spaces", "  " not in cleaned, f"double spaces found: '{cleaned}'")

# --- Chunking ---
from app.services.chunking import chunk_pages, get_chunk_stats

all_pages = extract_document(txt_path, "txt")
chunks = chunk_pages(all_pages, chunk_size=300, chunk_overlap=30)
ok("Chunking produces chunks", len(chunks) > 0, f"got {len(chunks)} chunks")
ok("All chunks have content", all(len(c.content) > 0 for c in chunks))
ok("All chunks have page numbers", all(c.page_number >= 1 for c in chunks))
ok("Chunk indices are sequential", [c.chunk_index for c in chunks] == list(range(len(chunks))))
ok("No chunk exceeds 2x chunk_size", all(len(c.content) <= 600 for c in chunks),
   f"max chunk: {max(len(c.content) for c in chunks)}")

stats = get_chunk_stats(chunks)
ok("Stats returns count", stats["count"] == len(chunks))
print(f"       Chunks: {stats['count']}, avg size: {stats['avg_chunk_size']} chars, "
      f"pages: {stats['pages_covered']}")

# Verify overlap — adjacent chunks should share some text
if len(chunks) >= 2:
    c1_end = chunks[0].content[-30:]
    c2_start = chunks[1].content[:60]
    # Check that content from end of chunk 1 appears near start of chunk 2
    # (not an exact match because sentence-boundary splitting may adjust)
    ok("Overlap exists between adjacent chunks",
       chunks[1].char_start < chunks[0].char_end,
       f"chunk0 ends at {chunks[0].char_end}, chunk1 starts at {chunks[1].char_start}")

# ================================================================== #
#  PART 2: Integration tests — API upload and DB verification         #
# ================================================================== #

print("\n=== PART 2: Integration Tests (API upload) ===\n")

with httpx.Client(base_url=BASE, timeout=30) as client:

    # Register + login
    test_email = f"phase3_{int(time.time())}@ekis.dev"
    client.post("/api/v1/auth/register", json={
        "email": test_email, "full_name": "Phase3 Tester",
        "password": "TestPass123", "role": "admin"
    })
    r = client.post("/api/v1/auth/login", data={"username": test_email, "password": "TestPass123"})
    ok("Login succeeds", r.status_code == 200, r.text[:100])
    token = r.json().get("access_token", "")
    headers = {"Authorization": f"Bearer {token}"}

    # Create workspace
    r = client.post("/api/v1/workspaces",
        json={"name": "Phase3 Test WS", "description": "extraction test"},
        headers=headers)
    ok("Workspace created", r.status_code == 201, r.text[:100])
    ws_id = r.json().get("id")

    # --- Upload TXT ---
    with open(txt_path, "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("transformer_paper.txt", f, "text/plain")},
            headers=headers)
    ok("TXT upload returns 201", r.status_code == 201, r.text[:200])

    if r.status_code == 201:
        doc = r.json()
        txt_doc_id = doc["id"]
        ok("TXT is_processed=True", doc["is_processed"], f"error: {doc.get('processing_error')}")
        ok("TXT page_count set", doc["page_count"] is not None, f"page_count={doc['page_count']}")
        print(f"       Doc id={txt_doc_id}, pages={doc['page_count']}, processed={doc['is_processed']}")

        # Verify chunks were created
        r = client.get(f"/api/v1/documents/{txt_doc_id}/chunks?limit=5", headers=headers)
        ok("TXT chunks endpoint returns 200", r.status_code == 200, r.text[:100])
        if r.status_code == 200:
            chunks_resp = r.json()
            ok("TXT has chunks in DB", len(chunks_resp) > 0, f"got {len(chunks_resp)} chunks")
            if chunks_resp:
                c = chunks_resp[0]
                ok("Chunk has content", len(c["content"]) > 0)
                ok("Chunk has page_number", c["page_number"] is not None)
                ok("Chunk has chunk_index", c["chunk_index"] == 0)
                print(f"       First chunk preview: '{c['content'][:80]}...'")

    # --- Upload DOCX ---
    with open(docx_path, "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("ai_policy.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=headers)
    ok("DOCX upload returns 201", r.status_code == 201, r.text[:200])

    if r.status_code == 201:
        doc = r.json()
        docx_doc_id = doc["id"]
        ok("DOCX is_processed=True", doc["is_processed"], f"error: {doc.get('processing_error')}")
        print(f"       Doc id={docx_doc_id}, pages={doc['page_count']}, processed={doc['is_processed']}")

        r = client.get(f"/api/v1/documents/{docx_doc_id}/chunks?limit=3", headers=headers)
        if r.status_code == 200:
            chunks_resp = r.json()
            ok("DOCX has chunks in DB", len(chunks_resp) > 0)
            if chunks_resp:
                print(f"       First chunk preview: '{chunks_resp[0]['content'][:80]}...'")

    # --- Upload bad file type ---
    r = client.post("/api/v1/documents/upload",
        data={"workspace_id": str(ws_id)},
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        headers=headers)
    ok("Rejected bad file type (exe) → 400", r.status_code == 400, r.text[:100])

    # --- List documents ---
    r = client.get(f"/api/v1/documents?workspace_id={ws_id}", headers=headers)
    ok("Document list returns 200", r.status_code == 200)
    if r.status_code == 200:
        doc_list = r.json()
        ok("Document list has total", "total" in doc_list)
        ok("Two documents in list", doc_list["total"] == 2, f"total={doc_list['total']}")


print(f"\n{'='*45}")
print(f"Results: {passed} passed, {failed} failed")
print("="*45)
sys.exit(0 if failed == 0 else 1)
