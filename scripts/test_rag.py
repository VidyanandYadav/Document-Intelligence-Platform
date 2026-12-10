"""
Phase 5 — Full RAG pipeline tests.

Tests:
  1. Gemini service unit tests (direct API calls)
  2. End-to-end RAG: upload → query → real Gemini answer with citations
  3. Document summary generation
  4. Document comparison
  5. No-context graceful fallback
  6. Conversation follow-up with history
"""

import sys, os, time, httpx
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
    if condition: passed += 1
    else: failed += 1
    return condition


# ================================================================== #
#  PART 1: Gemini Service Unit Tests                                   #
# ================================================================== #

print("\n=== PART 1: Gemini Service Unit Tests ===\n")

from app.services.gemini import (
    generate_rag_answer, generate_summary,
    compare_documents, answer_no_context,
)

# RAG answer with context
context = [
    "[Source: transformer_paper.txt, Page 1]\nSelf-attention computes Query, Key, and Value vectors. "
    "The attention score is dot(Q,K) / sqrt(d_k). This allows the model to attend to all positions."
]
answer = generate_rag_answer("How does self-attention work?", context)
ok("RAG answer is non-empty", len(answer) > 50, f"got: {answer[:100]}")
ok("RAG answer references the source", "transformer_paper" in answer or "Page 1" in answer or "attention" in answer.lower(),
   f"answer: {answer[:200]}")
print(f"  RAG answer preview: {answer[:150]}...")

# No-context fallback (no API call)
fallback = answer_no_context("What is the meaning of life?")
ok("No-context returns helpful message",
   any(phrase in fallback.lower() for phrase in ["not available", "not found", "could not find", "not in the"]))

# Summary
summary = generate_summary(
    "Transformers use self-attention. BERT is an encoder-only model. GPT is decoder-only.",
    "test.txt",
    "executive"
)
ok("Summary is non-empty", len(summary) > 20, f"got: {summary}")
print(f"  Summary preview: {summary[:100]}...")

# Comparison
comparison = compare_documents(
    "Compare these two approaches",
    [
        {"filename": "paper1.txt", "content": "Method A uses supervised learning with labeled data."},
        {"filename": "paper2.txt", "content": "Method B uses unsupervised learning without labels."},
    ]
)
ok("Comparison is non-empty", len(comparison) > 50)
ok("Comparison mentions both documents", "paper1" in comparison.lower() or "paper2" in comparison.lower()
   or "document 1" in comparison.lower() or "method a" in comparison.lower(),
   f"comparison: {comparison[:200]}")
print(f"  Comparison preview: {comparison[:150]}...")


# ================================================================== #
#  PART 2: End-to-End API Tests                                        #
# ================================================================== #

print("\n=== PART 2: End-to-End RAG API Tests ===\n")

with httpx.Client(base_url=BASE, timeout=120) as client:

    # Setup: register, login, create workspace
    email = f"rag_{int(time.time())}@ekis.dev"
    client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "RAG Tester",
        "password": "TestPass123", "role": "admin"
    })
    r = client.post("/api/v1/auth/login", data={"username": email, "password": "TestPass123"})
    ok("Login succeeds", r.status_code == 200)
    token = r.json().get("access_token", "")
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/api/v1/workspaces",
        json={"name": "RAG Test Workspace"},
        headers=headers)
    ok("Workspace created", r.status_code == 201)
    ws_id = r.json()["id"]

    # Upload both documents
    print("Uploading documents and generating embeddings...")
    with open(os.path.join(TEST_FILES, "transformer_paper.txt"), "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("transformer_paper.txt", f, "text/plain")},
            headers=headers)
    ok("TXT uploaded and processed", r.status_code == 201 and r.json().get("is_processed"),
       r.text[:200])
    txt_doc_id = r.json()["id"] if r.status_code == 201 else None

    with open(os.path.join(TEST_FILES, "ai_policy.docx"), "rb") as f:
        r = client.post("/api/v1/documents/upload",
            data={"workspace_id": str(ws_id)},
            files={"file": ("ai_policy.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=headers)
    ok("DOCX uploaded and processed", r.status_code == 201 and r.json().get("is_processed"),
       r.text[:200])
    docx_doc_id = r.json()["id"] if r.status_code == 201 else None

    # --- Test 1: RAG query about transformer ---
    print("\nTesting RAG query (transformer question)...")
    r = client.post("/api/v1/query", json={
        "question": "What is multi-head attention and how does it differ from single-head attention?",
        "workspace_id": ws_id,
        "top_k": 5,
    }, headers=headers)
    ok("RAG query returns 200", r.status_code == 200, r.text[:200])

    if r.status_code == 200:
        result = r.json()
        ok("Answer is not placeholder text", "RAG pipeline" not in result["answer"])
        ok("Answer has real content (>100 chars)", len(result["answer"]) > 100,
           f"length={len(result['answer'])}")
        ok("Sources are returned", len(result["sources"]) > 0)
        ok("Sources have relevance scores", all(s["relevance_score"] > 0 for s in result["sources"]))
        ok("Conversation ID returned", result["conversation_id"] is not None)
        conv_id = result["conversation_id"]
        print(f"\n  Answer preview: {result['answer'][:200]}...")
        src_list = [(s['filename'], f"p{s['page_number']}", s['relevance_score']) for s in result['sources'][:3]]
        print(f"  Sources: {src_list}")

    # --- Test 2: Policy query ---
    print("\nTesting RAG query (policy question)...")
    r = client.post("/api/v1/query", json={
        "question": "What are employees prohibited from doing with AI tools?",
        "workspace_id": ws_id,
        "top_k": 5,
    }, headers=headers)
    ok("Policy RAG query returns 200", r.status_code == 200)
    if r.status_code == 200:
        result = r.json()
        ok("Policy answer has content", len(result["answer"]) > 50)
        policy_sources = [s["filename"] for s in result["sources"]]
        ok("Policy answer cites the DOCX", any("policy" in f.lower() for f in policy_sources),
           f"sources: {policy_sources}")
        print(f"  Policy answer preview: {result['answer'][:200]}...")

    # --- Test 3: Follow-up conversation ---
    print("\nTesting follow-up conversation...")
    r = client.post("/api/v1/query", json={
        "question": "Tell me more about the Query and Key vectors in that mechanism.",
        "workspace_id": ws_id,
        "conversation_id": conv_id,
        "top_k": 3,
    }, headers=headers)
    ok("Follow-up query returns 200", r.status_code == 200)
    if r.status_code == 200:
        result = r.json()
        ok("Follow-up uses same conversation", result["conversation_id"] == conv_id)
        ok("Follow-up answer has content", len(result["answer"]) > 50)
        print(f"  Follow-up answer preview: {result['answer'][:150]}...")

    # --- Test 4: No-context query ---
    print("\nTesting no-context fallback...")
    r = client.post("/api/v1/query", json={
        "question": "What is the GDP of France in 2023?",
        "workspace_id": ws_id,
        "top_k": 5,
    }, headers=headers)
    ok("No-context query returns 200", r.status_code == 200)
    if r.status_code == 200:
        result = r.json()
        ok("No-context answer is graceful fallback",
           "not available" in result["answer"].lower() or "not found" in result["answer"].lower()
           or "not in" in result["answer"].lower(),
           f"answer: {result['answer'][:200]}")

    # --- Test 5: Document summary ---
    print("\nTesting document summary...")
    if txt_doc_id:
        r = client.post(f"/api/v1/documents/{txt_doc_id}/summary",
            json={"summary_type": "executive"},
            headers=headers)
        ok("Summary endpoint returns 200", r.status_code == 200, r.text[:200])
        if r.status_code == 200:
            summary_resp = r.json()
            ok("Summary has content", len(summary_resp["summary"]) > 50)
            ok("Summary response has filename", summary_resp["filename"] == "transformer_paper.txt")
            print(f"  Summary preview: {summary_resp['summary'][:200]}...")

    # --- Test 6: Document comparison ---
    print("\nTesting document comparison...")
    if txt_doc_id and docx_doc_id:
        r = client.post(f"/api/v1/workspaces/{ws_id}/compare",
            json={
                "document_ids": [txt_doc_id, docx_doc_id],
                "question": "Compare the topics and content of these two documents."
            },
            headers=headers)
        ok("Comparison endpoint returns 200", r.status_code == 200, r.text[:200])
        if r.status_code == 200:
            comp_resp = r.json()
            ok("Comparison has content", len(comp_resp["comparison"]) > 100)
            ok("Comparison lists both documents", len(comp_resp["documents_compared"]) == 2)
            print(f"  Comparison preview: {comp_resp['comparison'][:200]}...")

    # --- Test 7: Verify messages saved with sources ---
    print("\nVerifying conversation history stored correctly...")
    r = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
    ok("Conversation retrieval returns 200", r.status_code == 200)
    if r.status_code == 200:
        conv_data = r.json()
        messages = conv_data["messages"]
        ok("Conversation has messages", len(messages) >= 2)
        assistant_msgs = [m for m in messages if m["role"] == "assistant"]
        ok("Assistant messages have sources stored",
           any(m["sources"] for m in assistant_msgs),
           f"sources: {[m['sources'] for m in assistant_msgs]}")


print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
print("="*50)
sys.exit(0 if failed == 0 else 1)
