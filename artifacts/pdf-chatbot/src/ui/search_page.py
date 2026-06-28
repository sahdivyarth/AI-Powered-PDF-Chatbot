"""
Keyword Search page — search across all indexed PDF pages.
"""

import re
import streamlit as st
from src.pdf_processor.extractor import keyword_search
from src.pdf_processor.vectorstore import store_exists


def show_search_page():
    st.header("🔍 Keyword Search")

    session_id = st.session_state.get("vector_session_id")
    if not session_id or not store_exists(session_id):
        st.warning("⚠️ No PDFs indexed yet. Please upload and process PDFs first.")
        return

    pages = st.session_state.get("all_pages", [])
    if not pages:
        st.warning("PDF pages not found in session. Please re-upload your PDFs.")
        return

    keyword = st.text_input(
        "Enter keyword to search",
        placeholder="e.g. machine learning, Chapter 3, conclusion…",
    )

    if st.button("🔎 Search", type="primary") and keyword:
        results = keyword_search(pages, keyword)
        st.session_state["search_results"] = results
        st.session_state["search_keyword"] = keyword

    results = st.session_state.get("search_results")
    kw = st.session_state.get("search_keyword", "")

    if results is not None:
        if not results:
            st.info(f'No results found for "{kw}".')
        else:
            st.success(f'Found **{len(results)}** matching page(s) for "**{kw}**"')
            for r in results:
                with st.expander(f"📄 {r['filename']} — Page {r['page_num']}"):
                    # Single-pass case-insensitive highlight using re.sub
                    highlighted = _highlight(r["snippet"], kw)
                    st.markdown(highlighted)


def _highlight(text: str, keyword: str) -> str:
    """Wrap every occurrence of keyword (case-insensitive) in violet bold markup."""
    if not keyword:
        return text
    escaped = re.escape(keyword)
    # re.sub with IGNORECASE does a single pass — no risk of double-highlighting
    return re.sub(
        escaped,
        lambda m: f"**:violet[{m.group(0)}]**",
        text,
        flags=re.IGNORECASE,
    )
