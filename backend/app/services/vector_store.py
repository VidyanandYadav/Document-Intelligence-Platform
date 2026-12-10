"""
ChromaDB vector store service.

What is ChromaDB?
  ChromaDB is an open-source vector database. It stores embeddings (vectors)
  alongside metadata and supports fast similarity search using approximate
  nearest-neighbour algorithms.

Why ChromaDB over FAISS?
  FAISS is a pure search library — it has no persistence, metadata storage,
  or filtering. ChromaDB is a full database: it persists to disk, stores
  metadata with each vector, and supports filtered queries
  (e.g. "search only within workspace 3").

Collection strategy:
  We use ONE collection for the entire EKIS system called "ekis_documents".
  Each chunk is stored with metadata that includes workspace_id and
  document_id. At search time we filter by workspace_id so a user's query
  only searches documents they have access to.

  Alternative (one collection per workspace) would require creating/deleting
  collections dynamically, which is slower and harder to manage.

Vector ID format:
  Each vector has a unique string ID: "doc_{document_id}_chunk_{chunk_index}"
  This makes it easy to look up and delete all vectors for a document.
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.core.config import settings

# Module-level ChromaDB client singleton
_chroma_client = None
_collection = None

COLLECTION_NAME = "ekis_documents"


@dataclass
class SearchResult:
    """One result from a semantic search."""
    chunk_id: str           # vector ID in ChromaDB: "doc_3_chunk_12"
    document_id: int
    chunk_index: int
    page_number: int
    content: str
    relevance_score: float  # cosine distance converted to similarity (0-1)
    workspace_id: int
    filename: str


def get_chroma_client():
    """
    Return the ChromaDB client singleton.
    Creates a persistent client on first call, stored at VECTOR_STORE_DIR.
    """
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        os.makedirs(settings.VECTOR_STORE_DIR, exist_ok=True)

        _chroma_client = chromadb.PersistentClient(
            path=settings.VECTOR_STORE_DIR,
        )
        print(f"ChromaDB client initialised at: {settings.VECTOR_STORE_DIR}")
    return _chroma_client


def get_collection():
    """
    Return the EKIS ChromaDB collection, creating it if it doesn't exist.

    get_or_create_collection: safe to call multiple times — returns the
    existing collection if it already exists.

    metadata={"hnsw:space": "cosine"}: tells ChromaDB to use cosine
    similarity for nearest-neighbour search, which works well for
    sentence embeddings (they are not unit-normalised by default).
    """
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        print(f"ChromaDB collection '{COLLECTION_NAME}' ready. "
              f"Vectors stored: {_collection.count()}")
    return _collection


def make_vector_id(document_id: int, chunk_index: int) -> str:
    """Generate a deterministic, unique string ID for a chunk's vector."""
    return f"doc_{document_id}_chunk_{chunk_index}"


def add_chunks(
    document_id: int,
    workspace_id: int,
    filename: str,
    chunks: List[Dict[str, Any]],
    embeddings: List[List[float]],
) -> List[str]:
    """
    Store chunk embeddings in ChromaDB.

    chunks: list of dicts with keys: chunk_index, content, page_number
    embeddings: list of vectors in the same order as chunks

    Returns the list of vector IDs that were stored.

    ChromaDB's add() takes parallel lists:
      ids        — unique string ID for each vector
      embeddings — the actual float vectors
      documents  — the text (stored for retrieval without hitting MySQL)
      metadatas  — dict of filterable metadata per vector
    """
    if not chunks or not embeddings:
        return []

    collection = get_collection()

    ids = []
    docs = []
    metas = []

    for chunk, _ in zip(chunks, embeddings):
        vid = make_vector_id(document_id, chunk["chunk_index"])
        ids.append(vid)
        docs.append(chunk["content"])
        metas.append({
            "document_id": document_id,
            "workspace_id": workspace_id,
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk.get("page_number", 1),
            "filename": filename,
        })

    # upsert: insert or update if the ID already exists
    # Safe to call on re-processing — old vectors are replaced
    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=docs,
        metadatas=metas,
    )

    return ids


def search_chunks(
    query_embedding: List[float],
    workspace_id: int,
    top_k: int = 5,
    document_ids: Optional[List[int]] = None,
) -> List[SearchResult]:
    """
    Find the top-k most semantically similar chunks to a query.

    workspace_id filter: only search within a specific workspace.
    document_ids filter (optional): restrict to specific documents.

    ChromaDB's query() returns results sorted by distance (ascending).
    We convert cosine distance → similarity score: score = 1 - distance
    (ChromaDB cosine distance is in [0, 2]; closer to 0 = more similar)
    """
    collection = get_collection()

    # Build the where filter
    # ChromaDB filter syntax uses {"$and": [...]} for multiple conditions
    if document_ids:
        where = {
            "$and": [
                {"workspace_id": {"$eq": workspace_id}},
                {"document_id": {"$in": document_ids}},
            ]
        }
    else:
        where = {"workspace_id": {"$eq": workspace_id}}

    # Check there are vectors to search
    total = collection.count()
    if total == 0:
        return []

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, total),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        print(f"ChromaDB query error: {e}")
        return []

    search_results = []
    if not results["ids"] or not results["ids"][0]:
        return []

    for i, vid in enumerate(results["ids"][0]):
        distance = results["distances"][0][i]
        # Convert cosine distance (0=identical, 2=opposite) to similarity (0-1)
        similarity = max(0.0, 1.0 - (distance / 2.0))
        meta = results["metadatas"][0][i]
        content = results["documents"][0][i]

        search_results.append(SearchResult(
            chunk_id=vid,
            document_id=meta["document_id"],
            chunk_index=meta["chunk_index"],
            page_number=meta.get("page_number", 1),
            content=content,
            relevance_score=round(similarity, 4),
            workspace_id=meta["workspace_id"],
            filename=meta.get("filename", ""),
        ))

    # Sort by relevance descending (highest score first)
    search_results.sort(key=lambda x: x.relevance_score, reverse=True)
    return search_results


def delete_document_vectors(document_id: int) -> int:
    """
    Remove all vectors belonging to a document from ChromaDB.
    Called when a document is deleted via the API.
    Returns the number of vectors deleted.
    """
    collection = get_collection()

    # Find all vectors for this document
    results = collection.get(
        where={"document_id": {"$eq": document_id}},
        include=[],
    )

    ids_to_delete = results["ids"]
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)

    return len(ids_to_delete)


def get_collection_stats() -> Dict[str, Any]:
    """Return summary statistics about the vector store."""
    collection = get_collection()
    return {
        "collection_name": COLLECTION_NAME,
        "total_vectors": collection.count(),
        "storage_path": settings.VECTOR_STORE_DIR,
    }
