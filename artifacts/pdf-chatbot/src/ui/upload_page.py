"""
PDF Upload page — handles file uploads, processing, and indexing.
"""

import streamlit as st
import uuid
from src.pdf_processor.extractor import extract_text_from_pdf, get_pdf_metadata, chunk_pages
from src.pdf_processor.vectorstore import build_vectorstore, store_exists
from src.auth.database import save_document


def show_upload_page():
    st.header("📤 Upload PDFs")
    st.markdown("Upload one or more PDF files to start chatting with them.")

    uploaded_files = st.file_uploader(
        "Drag & drop PDF files here or click to browse",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if not uploaded_files:
        st.info("No files uploaded yet. Upload PDFs above to get started.")
        _show_existing_files()
        return

    st.subheader(f"📋 {len(uploaded_files)} file(s) selected")
    for f in uploaded_files:
        size_kb = len(f.getvalue()) / 1024
        st.markdown(f"- **{f.name}** — {size_kb:.1f} KB")

    if st.button("⚙️ Process & Index", type="primary"):
        _process_files(uploaded_files)

    _show_existing_files()


def _process_files(uploaded_files):
    user_id = st.session_state.user["id"]

    if "vector_session_id" not in st.session_state:
        st.session_state.vector_session_id = f"user_{user_id}_{uuid.uuid4().hex[:8]}"

    session_id = st.session_state.vector_session_id

    all_chunks = []
    all_pages = []
    progress = st.progress(0, text="Extracting text…")
    total = len(uploaded_files)

    for i, file in enumerate(uploaded_files):
        progress.progress(i / total, text=f"Extracting: {file.name}")
        pdf_bytes = file.getvalue()
        meta = get_pdf_metadata(pdf_bytes)
        pages = extract_text_from_pdf(pdf_bytes, file.name)
        all_pages.extend(pages)
        chunks = chunk_pages(pages)
        all_chunks.extend(chunks)
        save_document(user_id, file.name, meta["page_count"], meta["file_size"])
        progress.progress((i + 1) / total, text=f"Chunked: {file.name} ({len(chunks)} chunks)")

    st.session_state.all_pages = all_pages

    progress.progress(0.9, text="Embedding & building vector index (this may take ~30s)…")
    with st.spinner("Calling Gemini embeddings API…"):
        build_vectorstore(all_chunks, session_id)

    progress.progress(1.0, text="Done!")
    st.success(
        f"✅ Indexed {len(uploaded_files)} file(s) — {len(all_chunks)} chunks across "
        f"{len(all_pages)} pages. Ready to chat!"
    )
    st.balloons()


def _show_existing_files():
    from src.auth.database import get_user_documents
    user_id = st.session_state.user["id"]
    docs = get_user_documents(user_id)
    if docs:
        st.subheader("📁 Your Uploaded Documents")
        for doc in docs:
            size_kb = doc.file_size / 1024
            st.markdown(
                f"- **{doc.filename}** — {doc.page_count} pages, {size_kb:.1f} KB "
                f"*(uploaded {doc.uploaded_at.strftime('%Y-%m-%d')})*"
            )
