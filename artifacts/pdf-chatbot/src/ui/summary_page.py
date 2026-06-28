"""
AI Summary page — generate short, detailed, bullet-point, and chapter-wise summaries.
"""

import streamlit as st
import traceback
from src.ai.chatbot import generate_summary
from src.pdf_processor.vectorstore import store_exists
from src.utils.export import export_text_to_pdf, export_text_to_docx


def show_summary_page():
    st.header("📝 AI Summary")

    session_id = st.session_state.get("vector_session_id")
    if not session_id or not store_exists(session_id):
        st.warning("⚠️ No PDFs indexed yet. Please upload and process PDFs first.")
        return

    pages = st.session_state.get("all_pages", [])
    if not pages:
        st.warning("PDF pages not in session. Please re-upload and process your PDFs.")
        return

    full_text = "\n\n".join(p["text"] for p in pages)
    st.markdown(f"**{len(pages)} pages** available for summarisation.")

    summary_type = st.selectbox(
        "Summary Type",
        options=["short", "detailed", "bullet", "chapter"],
        format_func=lambda x: {
            "short":    "📌 Short Summary (3-5 sentences)",
            "detailed": "📄 Detailed Summary (comprehensive)",
            "bullet":   "• Bullet Point Summary",
            "chapter":  "📚 Chapter-wise Summary",
        }[x],
        key="summary_type_select",
    )

    if st.button("✨ Generate Summary", type="primary", use_container_width=True):
        with st.spinner(f"Generating {summary_type} summary with Gemini…"):
            try:
                summary = generate_summary(full_text, summary_type)
                st.session_state[f"summary_{summary_type}"] = summary
            except Exception as e:
                st.error(f"❌ Summary generation failed: {e}")
                with st.expander("Error details"):
                    st.code(traceback.format_exc())
                return

    # ── Display and export ────────────────────────────────────────────────────
    cache_key = f"summary_{summary_type}"
    if cache_key in st.session_state:
        summary_text = st.session_state[cache_key]
        st.subheader("Summary")
        st.markdown(summary_text)

        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "⬇️ Download as PDF",
                data=export_text_to_pdf("PDF Summary", summary_text),
                file_name=f"summary_{summary_type}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key=f"summary_dl_pdf_{summary_type}",
            )
        with col2:
            st.download_button(
                "⬇️ Download as DOCX",
                data=export_text_to_docx("PDF Summary", summary_text),
                file_name=f"summary_{summary_type}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key=f"summary_dl_docx_{summary_type}",
            )
