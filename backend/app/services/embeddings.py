"""
Embedding service using Sentence Transformers.

What is an embedding?
  An embedding is a fixed-size numerical vector (list of floats) that
  represents the semantic meaning of a piece of text. Texts with similar
  meanings produce vectors that are geometrically close to each other.

  Example:
    "How do transformers work?"  → [0.12, -0.45, 0.78, ...]  (384 floats)
    "Explain transformer models" → [0.14, -0.43, 0.76, ...]  (very close)
    "What is photosynthesis?"    → [-0.67, 0.21, -0.33, ...]  (far away)

Why Sentence Transformers?
  The sentence-transformers library wraps HuggingFace models with a clean
  API optimised for producing sentence-level embeddings. The default model
  'all-MiniLM-L6-v2' produces 384-dimensional vectors and runs fast on CPU.

Singleton pattern:
  Loading a transformer model takes ~2 seconds and uses ~90MB of RAM.
  We load it once at startup and reuse the same instance for all requests.
  The _model variable is None until the first call, then stays loaded.
"""

from typing import List, Optional
import numpy as np
from app.core.config import settings

# Module-level singleton — loaded once, reused forever
_model = None


def get_embedding_model():
    """
    Load and return the Sentence Transformer model.
    Uses a module-level singleton so the model is only loaded once.
    """
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        print(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
        dim = _model.get_embedding_dimension()
        print(f"Embedding model loaded. Vector size: {dim}")
    return _model


def embed_text(text: str) -> List[float]:
    """
    Generate a single embedding vector for one text string.

    Returns a list of floats (the vector).
    Used for embedding a user query at search time.
    """
    model = get_embedding_model()
    # encode() returns a numpy array; .tolist() converts to plain Python list
    # for JSON serialisation and ChromaDB compatibility
    vector = model.encode(text, convert_to_numpy=True)
    return vector.tolist()


def embed_texts(texts: List[str], batch_size: int = 32, show_progress: bool = False) -> List[List[float]]:
    """
    Generate embedding vectors for a list of texts.

    Processes in batches of `batch_size` to avoid memory spikes on large
    documents. Returns a list of vectors in the same order as the input.

    batch_size=32: a good default for CPU. Reduce if you hit memory limits.
    show_progress=True: prints a progress bar (useful for large batches).
    """
    if not texts:
        return []

    model = get_embedding_model()
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=show_progress,
        convert_to_numpy=True,
    )
    # vectors is shape (N, 384) numpy array — convert each row to a list
    return [v.tolist() for v in vectors]


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """
    Compute cosine similarity between two vectors.
    Returns a value between -1 (opposite) and 1 (identical).
    Values above 0.7 generally indicate strong semantic similarity.

    Used in tests to verify that similar texts produce close vectors.
    """
    a = np.array(vec_a)
    b = np.array(vec_b)
    dot = np.dot(a, b)
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    if norm == 0:
        return 0.0
    return float(dot / norm)


def get_embedding_dimension() -> int:
    """Return the vector dimension of the loaded model."""
    return get_embedding_model().get_embedding_dimension()
