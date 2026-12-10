"""
Semantic search service.

Combines the embedding model and ChromaDB to answer:
"Given a user's question, which stored text chunks are most relevant?"

Flow:
  1. Embed the user's query → query_vector
  2. Search ChromaDB for vectors close to query_vector (filtered by workspace)
  3. Load full chunk metadata from MySQL (page numbers, document names)
  4. Return ranked results with relevance scores

This is the retrieval step of RAG (Retrieval-Augmented Generation).
The retrieved chunks become the context we pass to the LLM in Phase 6.
"""

from typing import List, Optional
from sqlalchemy.orm import Session

from app.services.embeddings import embed_text
from app.services.vector_store import search_chunks, SearchResult
from app.models.document import Document, DocumentChunk
from app.schemas.conversation import SourceCitation


def semantic_search(
    query: str,
    workspace_id: int,
    db: Session,
    top_k: int = 5,
    document_ids: Optional[List[int]] = None,
    min_score: float = 0.0,
) -> List[SourceCitation]:
    """
    Find the most semantically relevant chunks for a query.

    Args:
        query:        the user's natural-language question
        workspace_id: only search within this workspace
        db:           SQLAlchemy session for fetching full metadata
        top_k:        maximum number of results to return
        document_ids: restrict search to specific documents (optional)
        min_score:    discard results below this relevance score (0.0 = keep all)

    Returns a list of SourceCitation objects, ranked by relevance score.
    """
    # Step 1: Embed the query
    query_vector = embed_text(query)

    # Step 2: Search ChromaDB
    raw_results: List[SearchResult] = search_chunks(
        query_embedding=query_vector,
        workspace_id=workspace_id,
        top_k=top_k,
        document_ids=document_ids,
    )

    # Step 3: Filter by minimum score
    raw_results = [r for r in raw_results if r.relevance_score >= min_score]

    if not raw_results:
        return []

    # Step 4: Enrich with full metadata from MySQL
    # ChromaDB already has the content, page_number, and filename from storage
    # We fetch the Document row only to get any additional metadata we need
    citations: List[SourceCitation] = []
    for result in raw_results:
        # Create a short excerpt (first 200 chars) for display in the UI
        excerpt = result.content[:200].strip()
        if len(result.content) > 200:
            excerpt += "..."

        citations.append(SourceCitation(
            document_id=result.document_id,
            filename=result.filename,
            page_number=result.page_number,
            chunk_index=result.chunk_index,
            relevance_score=result.relevance_score,
            excerpt=excerpt,
        ))

    return citations


def search_across_documents(
    query: str,
    workspace_id: int,
    db: Session,
    top_k: int = 5,
) -> dict:
    """
    Extended search that also returns the full chunk content for RAG context.

    Returns:
        {
          "citations": List[SourceCitation],   — for displaying to the user
          "context_chunks": List[str],          — full text for LLM context
          "total_searched": int,
        }
    """
    query_vector = embed_text(query)

    raw_results = search_chunks(
        query_embedding=query_vector,
        workspace_id=workspace_id,
        top_k=top_k,
    )

    if not raw_results:
        return {"citations": [], "context_chunks": [], "total_searched": 0}

    citations = []
    context_chunks = []

    for result in raw_results:
        excerpt = result.content[:200].strip()
        if len(result.content) > 200:
            excerpt += "..."

        citations.append(SourceCitation(
            document_id=result.document_id,
            filename=result.filename,
            page_number=result.page_number,
            chunk_index=result.chunk_index,
            relevance_score=result.relevance_score,
            excerpt=excerpt,
        ))

        # Full content for LLM — formatted with source reference
        context_chunks.append(
            f"[Source: {result.filename}, Page {result.page_number}]\n{result.content}"
        )

    return {
        "citations": citations,
        "context_chunks": context_chunks,
        "total_searched": len(raw_results),
    }
