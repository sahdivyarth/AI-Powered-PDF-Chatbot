"""
AI Chat page — question & answer interface with source references and confidence scores.
Shows a user-friendly rate-limit message instead of a raw API error.
"""

import streamlit as st
import json
import traceback
from src.ai.chatbot import answer_question
from src.pdf_processor.vectorstore import store_exists
from src.auth.database import save_chat_message, get_chat_history


def show_chat_page():
    st.header("💬 Chat with your PDFs")

    session_id = st.session_state.get("vector_session_id")
    user_id = st.session_state.user["id"]

    if not session_id or not store_exists(session_id):
        st.warning("⚠️ No PDFs indexed yet. Please go to **Upload PDFs** and process your files first.")
        return

    chat_key = f"chat_{user_id}"
    if chat_key not in st.session_state:
        db_msgs = get_chat_history(user_id, session_id)
        st.session_state[chat_key] = [
            {
                "role": m.role,
                "content": m.content,
                "sources": json.loads(m.sources) if m.sources else [],
                "confidence": m.confidence,
            }
            for m in db_msgs
        ]

    messages = st.session_state[chat_key]

    # ── Hint when no messages ────────────────────────────────────────────────
    if not messages:
        st.info("💡 Ask anything about your uploaded PDFs! e.g. 'Summarise the main points' or 'What is on page 3?'")

    # ── Chat history display ─────────────────────────────────────────────────
    for msg in messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                _render_metadata(msg)

    # ── Chat input ────────────────────────────────────────────────────────────
    question = st.chat_input("Ask a question about your PDFs…")

    if question:
        with st.chat_message("user"):
            st.markdown(question)
        messages.append({"role": "user", "content": question, "sources": [], "confidence": None})
        save_chat_message(user_id, session_id, "user", question)

        with st.chat_message("assistant"):
            with st.spinner("Searching PDFs and thinking…"):
                try:
                    history_for_ai = [
                        {"role": m["role"], "content": m["content"]}
                        for m in messages[:-1]
                    ]
                    answer, sources, confidence = answer_question(question, session_id, history_for_ai)

                except RuntimeError as e:
                    err = str(e)
                    if "quota" in err.lower() or "rate" in err.lower() or "429" in err.lower():
                        answer = (
                            "⏳ **Rate limit reached.** You've hit the free-tier daily quota for the "
                            "Gemini API. Please wait a few minutes and try again.\n\n"
                            "💡 Tip: Visit [ai.dev/rate-limit](https://ai.dev/rate-limit) to check your usage, "
                            "or upgrade to a paid plan for higher limits."
                        )
                    else:
                        answer = f"❌ Error: {err}"
                    sources, confidence = [], 0.0

                except Exception as e:
                    answer = f"❌ Unexpected error: {e}"
                    sources, confidence = [], 0.0
                    with st.expander("Error details"):
                        st.code(traceback.format_exc())

            st.markdown(answer)
            ai_msg = {
                "role": "assistant",
                "content": answer,
                "sources": sources,
                "confidence": confidence,
            }
            _render_metadata(ai_msg)

        messages.append(ai_msg)
        save_chat_message(
            user_id, session_id, "assistant", answer,
            sources=json.dumps(sources),
            confidence=confidence,
        )

    # ── Clear chat ────────────────────────────────────────────────────────────
    if messages:
        st.divider()
        if st.button("🗑️ Clear Chat History"):
            st.session_state[chat_key] = []
            st.rerun()


def _render_metadata(msg: dict):
    sources = msg.get("sources", [])
    confidence = msg.get("confidence")

    cols = st.columns([3, 1])
    with cols[0]:
        if sources:
            with st.expander("📖 Sources"):
                for s in sources:
                    st.markdown(f"- **{s['filename']}** — Page {s['page_num']}")
    with cols[1]:
        if confidence is not None and confidence > 0:
            pct = int(confidence * 100)
            color = "#22c55e" if pct >= 70 else "#f59e0b" if pct >= 40 else "#ef4444"
            st.markdown(
                f"<div style='text-align:center;padding:6px;border-radius:8px;"
                f"background:{color}22;border:1px solid {color};color:{color};font-weight:600;'>"
                f"Confidence: {pct}%</div>",
                unsafe_allow_html=True,
            )
