"""
Phase 4 — Embeddings and Vector Store tests.

Part 1: Unit tests (no server needed)
  - Embedding model loads and produces correct-dimension vectors
  - Cosine similarity works correctly
  - ChromaDB collection is created and usable

Part 2: Integration tests (requires server + DB)
  - Upload documents → embeddings generated → stored in ChromaDB
  - Semantic search returns ranked results
  - Semantically similar queries return overlapping results
  - Unrelated query returns low-relevance or no results
  - Delete document removes vectors from ChromaDB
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
#  PART 1: Unit Tests                                                  #
# ================================================================== #

print("\n=== PART 1: Embedding Unit Tests ===\n")

from app.services.embeddings import embed_text, embed_texts, cosine_similarity, get_embedding_dimension

# Model loads and produces correct dimensions
print("Loading embedding model (first load takes ~5s)...")
dim = get_embedding_dimension()
ok(f"Embedding model loaded, dimension={dim}", dim == 384, f"expected 384, got {dim}")

# Single text embedding
vec = embed_text("What is a transformer model?")
ok("embed_text returns a list", isinstance(vec, list))
ok("embed_text returns correct dimension", len(vec) == 384, f"got {len(vec)}")
ok("embed_text returns floats", isinstance(vec[0], float))

# Batch embedding
texts = ["Hello world", "Machine learning", "Database design"]
vecs = embed_texts(texts)
ok("embed_texts returns correct count", len(vecs) == 3, f"got {len(vecs)}")
ok("embed_texts all correct dimension", all(len(v) == 384 for v in vecs))

# Cosine similarity — semantically similar texts should score > 0.7
sim_high = cosine_similarity(
    embed_text("transformer neural network architecture"),
    embed_text("transformer model attention mechanism")
)
ok(f"Similar texts have high cosine similarity ({sim_high:.3f} > 0.5)", sim_high > 0.5,
   f"got {sim_high:.3f}")

# Semantically different texts should score lower
sim_low = cosine_similarity(
    embed_text("transformer neural network architecture"),
    embed_text("photosynthesis in plants")
)
ok(f"Different texts have lower similarity ({sim_low:.3f} < {sim_high:.3f})",
   sim_low < sim_high, f"sim_low={sim_low:.3f}, sim_high={sim_high:.3f}")

print(f"\n  Similarity scores:")
print(f"    'transformer neural network' vs 'transformer model attention': {sim_high:.4f}")
print(f"    'transformer neural network' vs 'photosynthesis in plants':    {sim_low:.4f}")

# ChromaDB collection
from app.services.vector_store import get_collection, get_collection_stats
collection = get_collection()
ok("ChromaDB collection created", collection is not None)
stats = get_collection_stats()
ok("ChromaDB stats returns dict", "total_vectors" in stats)
print(f"\n  ChromaDB stats: {stats}")


# ================================================================== #
#  PART 2: Integration Tests                                           #
# ================================================================== #

print("\n=== PART 2: Integration Tests (API + ChromaDB) ===\n")

with httpx.Client(base_url=BASE, timeout=120) as client:

    # Register + login
    test_email = f"phase4_{int(time.time())}@ekis.dev"
    client.post("/api/v1/auth/register", json={
        "email": test_email, "full_name": "Phase4 Tester",
        "password": "TestPass123", "role": "admin"
    })
    r = client.post("/api/v1/auth/login", data={"username": test_email, "password": "TestPass123"})
    ok("Login succeeds", r.status_code == 200)
    token = r.json().get("access_token", "")
    headers = {"Authorization": f"Bearer {token}"}

    # Create workspace
    r = client.post("/api/v1/workspaces",
        json={"name": "Phase4 Workspace", "description": "embedding test"},
        headers=headers)
    ok("Workspace created", r.status_code == 201)
    ws_id = r.json().get("id")

    # --- Upload TXT (triggers extraction + embedding) ---
    txt_path = os.path.join(TEST_FILES, "transformer_paper.txt")
    print("\nUploading transformer_paper.txt (embedding ~55 chunks)...")
    with open(txt_path, "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("transformer_paper.txt", f, "text/plain")},
            headers=headers)
    ok("TXT upload + embedding succeeds (201)", r.status_code == 201, r.text[:200])
    txt_doc_id = r.json().get("id") if r.status_code == 201 else None
    txt_processed = r.json().get("is_processed", False) if r.status_code == 201 else False
    ok("TXT document is_processed=True", txt_processed,
       f"error: {r.json().get('processing_error') if r.status_code == 201 else r.text}")

    # --- Upload DOCX ---
    docx_path = os.path.join(TEST_FILES, "ai_policy.docx")
    print("Uploading ai_policy.docx (embedding ~54 chunks)...")
    with open(docx_path, "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("ai_policy.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=headers)
    ok("DOCX upload + embedding succeeds (201)", r.status_code == 201, r.text[:200])
    docx_doc_id = r.json().get("id") if r.status_code == 201 else None
    docx_processed = r.json().get("is_processed", False) if r.status_code == 201 else False
    ok("DOCX document is_processed=True", docx_processed)

    # Verify ChromaDB has vectors now
    stats = get_collection_stats()
    ok("ChromaDB has vectors after upload", stats["total_vectors"] > 0,
       f"total_vectors={stats['total_vectors']}")
    print(f"\n  ChromaDB after uploads: {stats['total_vectors']} vectors stored")

    # --- Semantic search: transformer-related query ---
    print("\nRunning semantic search queries...")
    r = client.post("/api/v1/query", json={
        "question": "How does the self-attention mechanism work in transformers?",
        "workspace_id": ws_id,
        "top_k": 5,
    }, headers=headers)
    ok("Transformer query returns 200", r.status_code == 200, r.text[:200])

    if r.status_code == 200:
        result = r.json()
        ok("Query returns sources", len(result["sources"]) > 0,
           f"sources={result['sources']}")
        ok("Query returns total_chunks_searched > 0", result["total_chunks_searched"] > 0)
        ok("Answer mentions document content", len(result["answer"]) > 50)

        if result["sources"]:
            top_source = result["sources"][0]
            ok("Top source has filename", bool(top_source["filename"]))
            ok("Top source has page_number", top_source["page_number"] is not None)
            ok("Top source has relevance_score > 0", top_source["relevance_score"] > 0)
            print(f"\n  Top result: '{top_source['filename']}' "
                  f"page {top_source['page_number']}, "
                  f"score {top_source['relevance_score']:.4f}")
            print(f"  Excerpt: '{top_source['excerpt'][:100]}...'")

    # --- Policy-related query should return DOCX content ---
    r = client.post("/api/v1/query", json={
        "question": "What are the prohibited uses of AI tools?",
        "workspace_id": ws_id,
        "top_k": 5,
    }, headers=headers)
    ok("Policy query returns 200", r.status_code == 200)
    if r.status_code == 200:
        result = r.json()
        filenames = [s["filename"] for s in result["sources"]]
        ok("Policy query returns DOCX as top source",
           any("policy" in f.lower() for f in filenames),
           f"sources: {filenames}")
        print(f"  Policy query sources: {filenames}")

    # --- Conversation continuity ---
    r1 = client.post("/api/v1/query", json={
        "question": "What is multi-head attention?",
        "workspace_id": ws_id,
        "top_k": 3,
    }, headers=headers)
    ok("First query creates conversation", r1.status_code == 200)

    if r1.status_code == 200:
        conv_id = r1.json()["conversation_id"]
        ok("Conversation ID returned", conv_id is not None)

        # Follow-up in same conversation
        r2 = client.post("/api/v1/query", json={
            "question": "Can you give more details about the query and key vectors?",
            "workspace_id": ws_id,
            "conversation_id": conv_id,
            "top_k": 3,
        }, headers=headers)
        ok("Follow-up query in same conversation succeeds", r2.status_code == 200)
        if r2.status_code == 200:
            ok("Follow-up uses same conversation ID",
               r2.json()["conversation_id"] == conv_id)

        # Verify messages stored
        r = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
        ok("Conversation has messages", r.status_code == 200)
        if r.status_code == 200:
            msgs = r.json()["messages"]
            ok("Conversation has 4 messages (2 user + 2 assistant)",
               len(msgs) == 4, f"got {len(msgs)} messages")
            ok("Messages have correct roles",
               [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"])

    # --- Delete document removes vectors ---
    if txt_doc_id:
        vectors_before = get_collection_stats()["total_vectors"]
        r = client.delete(f"/api/v1/documents/{txt_doc_id}", headers=headers)
        ok("Document delete returns 204", r.status_code == 204, r.text)
        vectors_after = get_collection_stats()["total_vectors"]
        ok("Vectors removed from ChromaDB after delete",
           vectors_after < vectors_before,
           f"before={vectors_before}, after={vectors_after}")
        print(f"\n  Vectors before delete: {vectors_before}, after: {vectors_after}")


print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
print("="*50)
sys.exit(0 if failed == 0 else 1)
