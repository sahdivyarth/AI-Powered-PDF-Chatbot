"""
Export page — download chat history and summaries as PDF or DOCX.
Fix: download buttons are always rendered with pre-computed bytes
(nested st.download_button inside st.button blocks is a Streamlit anti-pattern
because clicking the outer button causes a rerender that removes the inner button).
"""

import streamlit as st
from src.auth.database import get_chat_history
from src.utils.export import export_chat_to_pdf, export_text_to_pdf, export_text_to_docx


def show_export_page():
    st.header("⬇️ Export")

    user_id = st.session_state.user["id"]
    session_id = st.session_state.get("vector_session_id")

    # ── Chat history export ───────────────────────────────────────────────────
    st.subheader("💬 Export Chat History")
    if session_id:
        db_msgs = get_chat_history(user_id, session_id)
        if db_msgs:
            msgs_for_export = [
                {
                    "role": m.role,
                    "content": m.content,
                    "confidence": m.confidence,
                    "created_at": m.created_at,
                }
                for m in db_msgs
            ]
            lines_for_docx = []
            for m in db_msgs:
                role = "You" if m.role == "user" else "AI Assistant"
                lines_for_docx.append(f"{role}: {m.content}\n")

            # Pre-compute export bytes so download_button is always clickable
            chat_pdf_bytes = export_chat_to_pdf(msgs_for_export)
            chat_docx_bytes = export_text_to_docx("Chat History", "\n".join(lines_for_docx))

            col1, col2 = st.columns(2)
            with col1:
                st.download_button(
                    "⬇️ Download Chat as PDF",
                    data=chat_pdf_bytes,
                    file_name="chat_history.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            with col2:
                st.download_button(
                    "⬇️ Download Chat as DOCX",
                    data=chat_docx_bytes,
                    file_name="chat_history.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )
        else:
            st.info("No chat history yet. Start chatting first, then come back here to export.")
    else:
        st.info("No active session. Upload PDFs and start chatting first.")

    st.divider()

    # ── Summary export ────────────────────────────────────────────────────────
    st.subheader("📝 Export Summaries")

    summary_types = ["short", "detailed", "bullet", "chapter"]
    available = [s for s in summary_types if f"summary_{s}" in st.session_state]

    if not available:
        st.info("No summaries generated yet. Go to the **Summary** page and generate one first.")
    else:
        for stype in available:
            summary_text = st.session_state.get(f"summary_{stype}", "")
            if not summary_text:
                continue
            label = stype.capitalize()
            with st.expander(f"📄 {label} Summary", expanded=True):
                st.markdown(summary_text[:300] + "…" if len(summary_text) > 300 else summary_text)
                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        f"⬇️ {label} Summary as PDF",
                        data=export_text_to_pdf(f"{label} Summary", summary_text),
                        file_name=f"summary_{stype}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key=f"dl_pdf_{stype}",
                    )
                with col2:
                    st.download_button(
                        f"⬇️ {label} Summary as DOCX",
                        data=export_text_to_docx(f"{label} Summary", summary_text),
                        file_name=f"summary_{stype}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True,
                        key=f"dl_docx_{stype}",
                    )
