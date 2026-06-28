"""
PDF Upload page — handles file uploads, processing, and indexing.
Warns the user before overwriting an existing active session.
"""

import streamlit as st
import uuid
import traceback
from src.pdf_processor.extractor import extract_text_from_pdf, get_pdf_metadata, chunk_pages
from src.pdf_processor.vectorstore import build_vectorstore, store_exists
from src.auth.database import save_document


def show_upload_page():
    st.header("📤 Upload PDFs")
    st.markdown("Upload one or more PDF files to start chatting with them.")

    uploaded_files = st.file_uploader(
        "Drag & drop PDF files here, or click to browse",
        type=["pdf"],
        accept_multiple_files=True,
        key="pdf_uploader",
    )

    if not uploaded_files:
        st.info("No files selected yet. Upload PDFs above to get started.")
        _show_existing_files()
        return

    st.subheader(f"📋 {len(uploaded_files)} file(s) selected")
    for f in uploaded_files:
        size_kb = len(f.getvalue()) / 1024
        st.markdown(f"- **{f.name}** — {size_kb:.1f} KB")

    # Warn if there's already an active session
    session_id = st.session_state.get("vector_session_id")
    if session_id and store_exists(session_id):
        pages_loaded = len(st.session_state.get("all_pages", []))
        st.warning(
            f"⚠️ You already have **{pages_loaded} pages** indexed in the current session. "
            "Processing these files will **replace** that index. Continue?"
        )

    if st.button("⚙️ Process & Index", type="primary", use_container_width=True):
        _process_files(uploaded_files)

    _show_existing_files()


def _process_files(uploaded_files):
    user_id = st.session_state.user["id"]

    # Always create a fresh session ID when re-indexing
    st.session_state.vector_session_id = f"user_{user_id}_{uuid.uuid4().hex[:8]}"
    session_id = st.session_state.vector_session_id

    # Clear stale chat and summary state from the previous session
    for key in list(st.session_state.keys()):
        if key.startswith(("chat_", "summary_", "search_", "_last_lang")):
            del st.session_state[key]
    st.session_state.pop("all_pages", None)
    st.session_state.pop("translated_text", None)
    st.session_state.pop("pdf_translation", None)

    all_chunks = []
    all_pages = []
    progress = st.progress(0, text="Extracting text from PDFs…")
    total = len(uploaded_files)

    try:
        for i, file in enumerate(uploaded_files):
            progress.progress(i / total, text=f"Extracting: {file.name}")
            pdf_bytes = file.getvalue()
            meta = get_pdf_metadata(pdf_bytes)
            pages = extract_text_from_pdf(pdf_bytes, file.name)
            all_pages.extend(pages)
            chunks = chunk_pages(pages)
            all_chunks.extend(chunks)
            save_document(user_id, file.name, meta["page_count"], meta["file_size"])
            progress.progress(
                (i + 1) / total,
                text=f"Chunked {file.name}: {len(chunks)} chunks",
            )

        if not all_chunks:
            st.error("No text could be extracted from the uploaded PDFs. Make sure they contain selectable text.")
            return

        st.session_state.all_pages = all_pages

        progress.progress(0.92, text=f"Embedding {len(all_chunks)} chunks via Gemini (may take ~30s for large PDFs)…")
        build_vectorstore(all_chunks, session_id)

        progress.progress(1.0, text="Done!")
        st.success(
            f"✅ Successfully indexed **{len(uploaded_files)} file(s)** — "
            f"**{len(all_chunks)} chunks** across **{len(all_pages)} pages**. "
            "Head over to the **Chat** page to start asking questions!"
        )
        st.balloons()

    except Exception as e:
        st.error(f"❌ Processing failed: {e}")
        with st.expander("Full error details"):
            st.code(traceback.format_exc())


def _show_existing_files():
    from src.auth.database import get_user_documents
    user_id = st.session_state.user["id"]
    docs = get_user_documents(user_id)

    session_id = st.session_state.get("vector_session_id")
    if session_id and store_exists(session_id):
        pages_loaded = len(st.session_state.get("all_pages", []))
        st.success(f"✅ Vector index active — {pages_loaded} pages in memory")

    if docs:
        st.subheader("📁 Your Previously Uploaded Documents")
        for doc in docs:
            size_kb = doc.file_size / 1024
            st.markdown(
                f"- **{doc.filename}** — {doc.page_count} pages, {size_kb:.1f} KB "
                f"*(uploaded {doc.uploaded_at.strftime('%Y-%m-%d')})*"
            )
