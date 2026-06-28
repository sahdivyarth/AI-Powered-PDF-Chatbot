"""
Lightweight vector store backed by numpy cosine similarity.
No faiss or sentence-transformers required — uses Gemini embeddings.
"""

import os
import pickle
import numpy as np
from typing import List, Dict, Any, Optional

STORE_DIR = os.path.join(os.path.dirname(__file__), "../../data/vector_stores")
os.makedirs(STORE_DIR, exist_ok=True)


def _store_path(session_id: str) -> str:
    return os.path.join(STORE_DIR, f"{session_id}.pkl")


def build_vectorstore(chunks: List[Dict[str, Any]], session_id: str, embed_fn=None):
    """
    Embed chunks and save a numpy-backed vector store.
    embed_fn: callable(List[str]) -> List[List[float]].
    Defaults to src.ai.embeddings.embed_texts.
    """
    if embed_fn is None:
        from src.ai.embeddings import embed_texts as embed_fn

    texts = [c["text"] for c in chunks]
    metadatas = [{"page_num": c["page_num"], "filename": c["filename"]} for c in chunks]

    vectors = embed_fn(texts)
    matrix = np.array(vectors, dtype="float32")

    # Guarantee 2-D shape (num_chunks × embedding_dim)
    if matrix.ndim == 1:
        matrix = matrix.reshape(1, -1)

    # L2-normalise for cosine similarity via dot product
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    matrix = matrix / norms

    store = {"matrix": matrix, "texts": texts, "metadatas": metadatas}
    with open(_store_path(session_id), "wb") as f:
        pickle.dump(store, f)


def load_vectorstore(session_id: str):
    path = _store_path(session_id)
    if not os.path.exists(path):
        return None, None, None
    with open(path, "rb") as f:
        store = pickle.load(f)
    return store["matrix"], store["texts"], store["metadatas"]


def similarity_search(query: str, session_id: str, k: int = 6) -> List[Dict[str, Any]]:
    """Embed query and return top-k most similar chunks."""
    from src.ai.embeddings import embed_query

    matrix, texts, metadatas = load_vectorstore(session_id)
    if matrix is None or len(texts) == 0:
        return []

    raw = embed_query(query)
    if not raw:
        return []

    qvec = np.array(raw, dtype="float32")
    norm = np.linalg.norm(qvec)
    if norm > 0:
        qvec = qvec / norm

    scores = matrix @ qvec  # cosine similarity (dot product of normalised vecs)
    k = min(k, len(texts))
    top_k_idx = np.argsort(scores)[::-1][:k]

    results = []
    for idx in top_k_idx:
        results.append({
            "text": texts[idx],
            "page_num": metadatas[idx]["page_num"],
            "filename": metadatas[idx]["filename"],
            "score": float(scores[idx]),
        })
    return results


def store_exists(session_id: str) -> bool:
    return os.path.exists(_store_path(session_id))


def delete_store(session_id: str):
    path = _store_path(session_id)
    if os.path.exists(path):
        os.remove(path)
