"""
Keyword Search page — search across all indexed PDF pages.
"""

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

    keyword = st.text_input("Enter keyword to search", placeholder="e.g. machine learning, Chapter 3, conclusion…")

    if st.button("🔎 Search", type="primary") and keyword:
        results = keyword_search(pages, keyword)
        st.session_state["search_results"] = results
        st.session_state["search_keyword"] = keyword

    # Display results
    results = st.session_state.get("search_results")
    kw = st.session_state.get("search_keyword", "")

    if results is not None:
        if not results:
            st.info(f'No results found for "{kw}".')
        else:
            st.success(f'Found **{len(results)}** matching page(s) for "**{kw}**"')
            for r in results:
                with st.expander(f"📄 {r['filename']} — Page {r['page_num']}"):
                    # Highlight the keyword in the snippet
                    snippet = r["snippet"]
                    highlighted = snippet.replace(
                        kw, f"**:violet[{kw}]**"
                    ).replace(
                        kw.lower(), f"**:violet[{kw.lower()}]**"
                    ).replace(
                        kw.upper(), f"**:violet[{kw.upper()}]**"
                    )
                    st.markdown(highlighted)
