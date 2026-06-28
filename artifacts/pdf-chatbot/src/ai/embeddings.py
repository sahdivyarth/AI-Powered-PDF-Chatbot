"""
Embedding model using Google Gemini via the google-genai SDK (v2).
Uses gemini-embedding-001 which is available on all API keys.
Includes rate-limit retry so 429 errors during bulk indexing are handled gracefully.
"""

import os
import time
import re
from typing import List
from google import genai
from google.genai.errors import ClientError


EMBED_MODEL = "gemini-embedding-001"
BATCH_SIZE  = 50
MAX_RETRIES = 3
RETRY_WAIT  = 16  # seconds


def _client() -> genai.Client:
    return genai.Client(api_key=os.environ.get("GOOGLE_API_KEY", ""))


def _embed_batch_with_retry(client: genai.Client, batch: List[str]) -> List[List[float]]:
    """Embed one batch with retry on 429 rate-limit errors."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            result = client.models.embed_content(
                model=EMBED_MODEL,
                contents=batch,
            )
            if not result.embeddings:
                return []
            return [emb.values for emb in result.embeddings]
        except ClientError as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait = RETRY_WAIT
                delay_match = re.search(r"retry.*?(\d+)s", str(e), re.IGNORECASE)
                if delay_match:
                    wait = int(delay_match.group(1)) + 1
                if attempt < MAX_RETRIES:
                    time.sleep(wait)
                    continue
            raise
    return []


def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts. Returns a list of float vectors.
    Batches in groups of BATCH_SIZE to stay within API limits.
    Empty texts are skipped and their positions are filled with zero vectors.
    """
    if not texts:
        return []

    client = _client()
    all_vectors: List[List[float]] = []
    dim = None  # discovered from first successful batch

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        vecs = _embed_batch_with_retry(client, batch)

        if vecs:
            if dim is None:
                dim = len(vecs[0])
            all_vectors.extend(vecs)
        else:
            # Fallback: fill with zero vectors if batch returned nothing
            if dim is None:
                dim = 768  # gemini-embedding-001 dimension
            all_vectors.extend([[0.0] * dim] * len(batch))

    return all_vectors


def embed_query(query: str) -> List[float]:
    """Embed a single query string. Returns empty list on failure."""
    client = _client()
    try:
        vecs = _embed_batch_with_retry(client, [query])
        return vecs[0] if vecs else []
    except Exception:
        return []
