"""
Dashboard page — user statistics overview.
"""

import streamlit as st
from src.auth.database import get_user_stats, get_user_documents


def show_dashboard_page():
    st.header("📊 Dashboard")

    user_id = st.session_state.user["id"]
    username = st.session_state.user["username"]
    stats = get_user_stats(user_id)
    docs = get_user_documents(user_id)

    st.markdown(f"### Welcome, **{username}** 👋")
    st.divider()

    # ── Metric cards ──────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("📄 Total PDFs", stats.total_pdfs if stats else 0)
    with c2:
        st.metric("📃 Pages Processed", stats.total_pages if stats else 0)
    with c3:
        st.metric("❓ Questions Asked", stats.questions_asked if stats else 0)
    with c4:
        storage_mb = (stats.storage_used / (1024 * 1024)) if stats else 0
        st.metric("💾 Storage Used", f"{storage_mb:.2f} MB")

    st.divider()

    # ── Active session info ───────────────────────────────────────────────────
    session_id = st.session_state.get("vector_session_id")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔵 Current Session")
        if session_id:
            from src.pdf_processor.vectorstore import store_exists
            indexed = store_exists(session_id)
            pages_loaded = len(st.session_state.get("all_pages", []))
            st.success("✅ Vector index active") if indexed else st.warning("⚠️ No index built")
            st.markdown(f"- Pages in memory: **{pages_loaded}**")
            st.markdown(f"- Session ID: `{session_id[:20]}…`")
        else:
            st.info("No active session. Upload PDFs to start.")

    with col2:
        st.subheader("📁 Recent Documents")
        if docs:
            for doc in docs[-5:]:  # last 5
                size_kb = doc.file_size / 1024
                st.markdown(
                    f"- **{doc.filename}** — {doc.page_count}p, {size_kb:.0f} KB"
                )
        else:
            st.info("No documents uploaded yet.")

    # ── Quick-start guide ─────────────────────────────────────────────────────
    st.divider()
    st.subheader("🚀 Quick Start")
    st.markdown("""
    1. **Upload** → Go to *Upload PDFs* and drag-drop your files  
    2. **Process** → Click *Process & Index* to embed and store content  
    3. **Chat** → Ask questions on the *Chat* page  
    4. **Summarise** → Generate summaries on the *Summary* page  
    5. **Search** → Find keywords on the *Search* page  
    6. **Translate** → Translate content on the *Translate* page  
    7. **Export** → Download chat or summaries from their respective pages  
    """)
