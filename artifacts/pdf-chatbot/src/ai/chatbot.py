"""
AI chatbot using Google Gemini via the google-genai SDK (v2).
Includes model fallback and rate-limit retry so free-tier quotas are handled gracefully.
"""

import os
import re
import time
from typing import List, Dict, Any, Tuple
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from src.pdf_processor.vectorstore import similarity_search


SYSTEM_PROMPT = """You are a precise PDF assistant. Your ONLY job is to answer questions
using the provided context extracted from the user's uploaded PDFs.

Rules:
1. Answer ONLY from the provided context. Never use outside knowledge.
2. If the answer is not in the context, say: "I could not find this information in the uploaded PDFs."
3. Always cite the page number and file name for each piece of information you use.
4. Be concise but complete.
5. At the end of your response, include a line like: "Confidence: 85%"
"""

# Models tried in order — falls back if one is rate-limited or unavailable
MODELS = [
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.5-flash",
    "gemini-flash-latest",
]

MAX_RETRIES = 2       # per model
RETRY_WAIT  = 16      # seconds between retries on 429


def _client() -> genai.Client:
    return genai.Client(api_key=os.environ.get("GOOGLE_API_KEY", ""))


def _generate(prompt: str, system: str = None) -> str:
    """
    Try each model in MODELS order.
    On 429 rate-limit: wait RETRY_WAIT seconds and retry up to MAX_RETRIES times,
    then move to the next model.
    """
    client = _client()
    config = types.GenerateContentConfig(
        temperature=0.2,
        max_output_tokens=2048,
        system_instruction=system,
    )

    last_error = None
    for model in MODELS:
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=config,
                )
                return response.text
            except ClientError as e:
                last_error = e
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    # Extract suggested retry delay if available
                    wait = RETRY_WAIT
                    delay_match = re.search(r"retry.*?(\d+)s", str(e), re.IGNORECASE)
                    if delay_match:
                        wait = int(delay_match.group(1)) + 1
                    if attempt < MAX_RETRIES:
                        time.sleep(wait)
                        continue       # retry same model
                    else:
                        break          # move to next model
                else:
                    break              # non-rate-limit error → try next model
            except Exception as e:
                last_error = e
                break                  # unexpected error → try next model

    # All models exhausted
    raise RuntimeError(
        f"All Gemini models are unavailable. Last error: {last_error}\n\n"
        "If you are on the free tier, you may have hit your daily request quota. "
        "Please wait a few minutes and try again, or check your quota at "
        "https://ai.dev/rate-limit"
    )


def answer_question(
    question: str,
    session_id: str,
    chat_history: List[Dict[str, str]] = None,
) -> Tuple[str, List[Dict[str, Any]], float]:
    """
    Retrieve relevant chunks, build prompt, get answer from Gemini.
    Returns: (answer, sources, confidence)
    """
    chunks = similarity_search(question, session_id, k=6)

    if not chunks:
        return (
            "No PDF content has been indexed yet. Please upload and process PDFs first.",
            [],
            0.0,
        )

    # Build context block with source metadata
    context_parts = []
    sources = []
    seen = set()
    for chunk in chunks:
        key = (chunk["filename"], chunk["page_num"])
        if key not in seen:
            seen.add(key)
            sources.append({"filename": chunk["filename"], "page_num": chunk["page_num"]})
        context_parts.append(
            f"[File: {chunk['filename']}, Page {chunk['page_num']}]\n{chunk['text']}"
        )
    context_text = "\n\n---\n\n".join(context_parts)

    # Build conversation history as plain text turns
    history_text = ""
    if chat_history:
        for turn in chat_history[-6:]:
            role = "User" if turn["role"] == "user" else "Assistant"
            history_text += f"{role}: {turn['content']}\n\n"

    prompt = (
        f"Context from PDFs:\n{context_text}\n\n"
        + (f"Previous conversation:\n{history_text}\n" if history_text else "")
        + f"Question: {question}\n\n"
        "Answer using only the context above. Cite page references. "
        "End with a Confidence score (0-100%)."
    )

    answer_text = _generate(prompt, system=SYSTEM_PROMPT)

    # Extract confidence score
    confidence = 0.75
    match = re.search(r"[Cc]onfidence[:\s]+(\d+)%", answer_text)
    if match:
        confidence = int(match.group(1)) / 100.0

    return answer_text, sources, confidence


def generate_summary(pages_text: str, summary_type: str = "short") -> str:
    """Generate summaries of different types using Gemini."""
    prompts = {
        "short":    "Write a concise executive summary (3-5 sentences) of the following document.",
        "detailed": "Write a comprehensive, detailed summary covering all major topics.",
        "bullet":   "Summarise as structured bullet points grouped under clear headings.",
        "chapter":  "Identify and summarise each chapter or major section with clear labels.",
    }
    instruction = prompts.get(summary_type, prompts["short"])
    truncated = pages_text[:12000]
    if len(pages_text) > 12000:
        truncated += "\n\n[Note: Document truncated. Showing first portion.]"
    return _generate(f"{instruction}\n\nDocument:\n{truncated}")
