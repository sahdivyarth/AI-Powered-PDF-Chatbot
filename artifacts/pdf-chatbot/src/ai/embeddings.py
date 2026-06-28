"""
Embedding model using Google Gemini text-embedding-004.
No local model download required — uses the same GOOGLE_API_KEY.
"""

import os
from functools import lru_cache
from typing import List
import google.generativeai as genai


def get_api_key() -> str:
    return os.environ.get("GOOGLE_API_KEY", "")


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts using Gemini text-embedding-004.
    Returns a list of float vectors.
    """
    genai.configure(api_key=get_api_key())
    vectors = []
    # Batch in groups of 100 (API limit)
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        result = genai.embed_content(
            model="models/text-embedding-004",
            content=batch,
            task_type="retrieval_document",
        )
        vectors.extend(result["embedding"])
    return vectors


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    genai.configure(api_key=get_api_key())
    result = genai.embed_content(
        model="models/text-embedding-004",
        content=query,
        task_type="retrieval_query",
    )
    return result["embedding"]
