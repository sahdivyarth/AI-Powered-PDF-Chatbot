"""
AI Summary page — generate short, detailed, bullet-point, and chapter-wise summaries.
"""

import streamlit as st
from src.ai.chatbot import generate_summary
from src.pdf_processor.vectorstore import store_exists


def show_summary_page():
    st.header("📝 AI Summary")

    session_id = st.session_state.get("vector_session_id")
    if not session_id or not store_exists(session_id):
        st.warning("⚠️ No PDFs indexed yet. Please upload and process PDFs first.")
        return

    pages = st.session_state.get("all_pages", [])
    if not pages:
        st.warning("PDF pages not found in session. Please re-upload your PDFs.")
        return

    # Join all page text
    full_text = "\n\n".join(p["text"] for p in pages)

    st.markdown(f"**{len(pages)} pages** loaded for summarisation.")

    summary_type = st.selectbox(
        "Summary Type",
        options=["short", "detailed", "bullet", "chapter"],
        format_func=lambda x: {
            "short": "📌 Short Summary (3-5 sentences)",
            "detailed": "📄 Detailed Summary (comprehensive)",
            "bullet": "• Bullet Point Summary",
            "chapter": "📚 Chapter-wise Summary",
        }[x],
    )

    if st.button("✨ Generate Summary", type="primary", use_container_width=True):
        with st.spinner(f"Generating {summary_type} summary with Gemini…"):
            summary = generate_summary(full_text, summary_type)

        st.session_state[f"summary_{summary_type}"] = summary

    # Display cached summary
    key = f"summary_{summary_type}"
    if key in st.session_state:
        st.subheader("Summary")
        st.markdown(st.session_state[key])

        # Export buttons
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            from src.utils.export import export_text_to_pdf
            pdf_bytes = export_text_to_pdf("PDF Summary", st.session_state[key])
            st.download_button(
                "⬇️ Download as PDF",
                data=pdf_bytes,
                file_name="summary.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with col2:
            from src.utils.export import export_text_to_docx
            docx_bytes = export_text_to_docx("PDF Summary", st.session_state[key])
            st.download_button(
                "⬇️ Download as DOCX",
                data=docx_bytes,
                file_name="summary.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
