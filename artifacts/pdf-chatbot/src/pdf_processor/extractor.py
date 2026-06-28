"""
PDF text extraction and chunking using PyMuPDF (fitz).
Handles large PDFs efficiently with page-level metadata.
"""

import fitz  # PyMuPDF
import os
from typing import List, Dict, Any


def extract_text_from_pdf(pdf_bytes: bytes, filename: str) -> List[Dict[str, Any]]:
    """
    Extract text from each page of a PDF.
    Returns a list of page dicts: {page_num, text, filename}.
    """
    pages = []
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                pages.append({
                    "page_num": page_num + 1,
                    "text": text.strip(),
                    "filename": filename,
                    "page_count": len(doc),
                })
        doc.close()
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from {filename}: {e}")
    return pages


def get_pdf_metadata(pdf_bytes: bytes) -> Dict[str, Any]:
    """Return basic metadata: page_count, file_size."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    meta = {
        "page_count": len(doc),
        "file_size": len(pdf_bytes),
    }
    doc.close()
    return meta


def chunk_pages(pages: List[Dict[str, Any]], chunk_size: int = 1000, overlap: int = 150) -> List[Dict[str, Any]]:
    """
    Split page text into overlapping chunks for embedding.
    Each chunk carries the source page number and filename as metadata.
    """
    chunks = []
    for page in pages:
        text = page["text"]
        words = text.split()
        step = chunk_size - overlap
        step = max(step, 1)

        for i in range(0, len(words), step):
            chunk_words = words[i: i + chunk_size]
            chunk_text = " ".join(chunk_words)
            if len(chunk_text.strip()) < 30:
                continue
            chunks.append({
                "text": chunk_text,
                "page_num": page["page_num"],
                "filename": page["filename"],
                "chunk_index": len(chunks),
            })
    return chunks


def keyword_search(pages: List[Dict[str, Any]], keyword: str) -> List[Dict[str, Any]]:
    """
    Search pages for a keyword (case-insensitive).
    Returns matching pages with highlighted snippets.
    """
    results = []
    kw_lower = keyword.lower()
    for page in pages:
        text = page["text"]
        if kw_lower in text.lower():
            # Extract up to 3 surrounding sentences
            sentences = text.replace("\n", " ").split(". ")
            matching_sentences = [s for s in sentences if kw_lower in s.lower()]
            snippet = ". ".join(matching_sentences[:3])
            results.append({
                "page_num": page["page_num"],
                "filename": page["filename"],
                "snippet": snippet[:500],
            })
    return results
