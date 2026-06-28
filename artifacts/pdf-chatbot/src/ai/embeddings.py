"""
Embedding model using Google Gemini via LangChain's GoogleGenerativeAIEmbeddings.
Uses langchain-google-genai (already installed) which targets the stable v1 API.
"""

import os
from typing import List
from langchain_google_genai import GoogleGenerativeAIEmbeddings


def _get_model() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=os.environ.get("GOOGLE_API_KEY", ""),
    )


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts. Returns a list of float vectors (list-of-lists).
    Batches automatically to stay within API limits.
    """
    model = _get_model()
    all_vectors: List[List[float]] = []
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vecs = model.embed_documents(batch)
        all_vectors.extend(vecs)
    return all_vectors


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    return _get_model().embed_query(query)
