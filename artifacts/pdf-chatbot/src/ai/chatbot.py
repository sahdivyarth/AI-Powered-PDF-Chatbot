"""
AI chatbot using Google Gemini via LangChain.
Answers questions strictly from the uploaded PDF context.
"""

import os
import re
from typing import List, Dict, Any, Tuple

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage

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


def get_llm():
    api_key = os.environ.get("GOOGLE_API_KEY", "")
    return ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=api_key,
        temperature=0.2,
        max_output_tokens=2048,
    )


def answer_question(
    question: str,
    session_id: str,
    chat_history: List[Dict[str, str]] = None,
) -> Tuple[str, List[Dict[str, Any]], float]:
    """
    Retrieve relevant chunks from vector store, build prompt, get answer from Gemini.
    Returns: (answer, sources, confidence)
    """
    chunks = similarity_search(question, session_id, k=6)

    if not chunks:
        return (
            "No PDF content has been indexed yet. Please upload and process PDFs first.",
            [],
            0.0,
        )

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

    messages = [SystemMessage(content=SYSTEM_PROMPT)]
    if chat_history:
        for turn in chat_history[-6:]:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            else:
                from langchain.schema import AIMessage
                messages.append(AIMessage(content=turn["content"]))

    user_message = f"""Context from PDFs:
{context_text}

Question: {question}

Answer using only the context above. Cite page references. End with a Confidence score (0-100%)."""
    messages.append(HumanMessage(content=user_message))

    llm = get_llm()
    response = llm.invoke(messages)
    answer_text = response.content

    # Extract confidence score
    confidence = 0.75
    match = re.search(r"[Cc]onfidence[:\s]+(\d+)%", answer_text)
    if match:
        confidence = int(match.group(1)) / 100.0

    return answer_text, sources, confidence


def generate_summary(pages_text: str, summary_type: str = "short") -> str:
    """Generate summaries of different types."""
    prompts = {
        "short": "Write a concise executive summary (3-5 sentences) of the following document.",
        "detailed": "Write a comprehensive, detailed summary of the following document, covering all major topics.",
        "bullet": "Summarise the following document as structured bullet points grouped under clear headings.",
        "chapter": "Identify and summarise each chapter or major section separately with clear labels.",
    }
    instruction = prompts.get(summary_type, prompts["short"])

    truncated = pages_text[:12000]
    if len(pages_text) > 12000:
        truncated += "\n\n[Note: Document truncated. Showing first portion.]"

    prompt = f"{instruction}\n\nDocument:\n{truncated}"
    llm = get_llm()
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content
