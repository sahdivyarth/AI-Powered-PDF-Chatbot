"""
Embedding model using Google Gemini via the google-genai SDK (v2).
Uses gemini-embedding-001 which is available on all API keys.
"""

import os
from typing import List
from google import genai


def _client() -> genai.Client:
    return genai.Client(api_key=os.environ.get("GOOGLE_API_KEY", ""))


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts. Returns a list of float vectors (list-of-lists).
    Batches in groups of 50 to stay safely within API limits.
    """
    client = _client()
    all_vectors: List[List[float]] = []
    batch_size = 50
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=batch,
        )
        for emb in result.embeddings:
            all_vectors.append(emb.values)
    return all_vectors


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    client = _client()
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=[query],
    )
    return result.embeddings[0].values
