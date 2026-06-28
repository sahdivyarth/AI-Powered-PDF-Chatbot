"""
Export page — download chat history and summaries as PDF or DOCX.
"""

import streamlit as st
import json
from src.auth.database import get_chat_history
from src.utils.export import export_chat_to_pdf, export_text_to_pdf, export_text_to_docx
from src.pdf_processor.vectorstore import store_exists


def show_export_page():
    st.header("⬇️ Export")

    user_id = st.session_state.user["id"]
    session_id = st.session_state.get("vector_session_id")

    st.subheader("💬 Export Chat History")
    if session_id:
        db_msgs = get_chat_history(user_id, session_id)
        if db_msgs:
            col1, col2 = st.columns(2)
            with col1:
                if st.button("⬇️ Download Chat as PDF", use_container_width=True):
                    msgs = [
                        {"role": m.role, "content": m.content,
                         "confidence": m.confidence, "created_at": m.created_at}
                        for m in db_msgs
                    ]
                    pdf_bytes = export_chat_to_pdf(msgs)
                    st.download_button(
                        "📥 Save Chat PDF",
                        data=pdf_bytes,
                        file_name="chat_history.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
            with col2:
                if st.button("⬇️ Download Chat as DOCX", use_container_width=True):
                    lines = []
                    for m in db_msgs:
                        role = "You" if m.role == "user" else "AI Assistant"
                        lines.append(f"{role}: {m.content}")
                        lines.append("")
                    docx_bytes = export_text_to_docx("Chat History", "\n".join(lines))
                    st.download_button(
                        "📥 Save Chat DOCX",
                        data=docx_bytes,
                        file_name="chat_history.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True,
                    )
        else:
            st.info("No chat history yet. Start chatting to export.")
    else:
        st.info("No active session. Upload PDFs and chat first.")

    st.divider()
    st.subheader("📝 Export Summary")

    summary_types = ["short", "detailed", "bullet", "chapter"]
    available = [s for s in summary_types if f"summary_{s}" in st.session_state]

    if not available:
        st.info("No summaries generated yet. Go to the Summary page first.")
    else:
        for stype in available:
            summary_text = st.session_state.get(f"summary_{stype}", "")
            if summary_text:
                label = stype.capitalize()
                with st.expander(f"📄 {label} Summary"):
                    col1, col2 = st.columns(2)
                    with col1:
                        pdf_bytes = export_text_to_pdf(f"{label} Summary", summary_text)
                        st.download_button(
                            f"⬇️ {label} Summary PDF",
                            data=pdf_bytes,
                            file_name=f"summary_{stype}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                    with col2:
                        docx_bytes = export_text_to_docx(f"{label} Summary", summary_text)
                        st.download_button(
                            f"⬇️ {label} Summary DOCX",
                            data=docx_bytes,
                            file_name=f"summary_{stype}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True,
                        )
