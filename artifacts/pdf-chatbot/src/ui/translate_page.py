"""
Translation page — translate selected text or entire PDF content.
"""

import streamlit as st
from src.ai.translator import translate_text, get_supported_languages
from src.pdf_processor.vectorstore import store_exists


def show_translate_page():
    st.header("🌐 Translation")

    languages = get_supported_languages()

    col1, col2 = st.columns(2)
    with col1:
        source_lang = st.selectbox("Source Language", languages, index=0)
    with col2:
        # Default target to Hindi (index 1)
        target_lang = st.selectbox("Target Language", languages, index=1)

    st.divider()

    tab_text, tab_pdf = st.tabs(["Translate Selected Text", "Translate Entire PDF"])

    with tab_text:
        _translate_text_tab(source_lang, target_lang)

    with tab_pdf:
        _translate_pdf_tab(source_lang, target_lang)


def _translate_text_tab(source_lang: str, target_lang: str):
    text = st.text_area(
        "Enter text to translate",
        height=200,
        placeholder="Paste any text here and click Translate…",
    )
    if st.button("🌐 Translate Text", type="primary") and text.strip():
        with st.spinner(f"Translating {source_lang} → {target_lang}…"):
            try:
                result = translate_text(text, source_lang, target_lang)
                st.session_state["translated_text"] = result
            except Exception as e:
                st.error(f"Translation error: {e}")

    if "translated_text" in st.session_state:
        st.subheader("Translation")
        st.text_area("Translated text", value=st.session_state["translated_text"], height=200, disabled=True)


def _translate_pdf_tab(source_lang: str, target_lang: str):
    session_id = st.session_state.get("vector_session_id")
    if not session_id or not store_exists(session_id):
        st.warning("No PDFs indexed yet. Upload PDFs first.")
        return

    pages = st.session_state.get("all_pages", [])
    if not pages:
        st.warning("PDF pages not found in session. Re-upload PDFs first.")
        return

    st.markdown(f"**{len(pages)} pages** will be translated.")
    st.warning("⚠️ Translating a large PDF may take a while. Only the first 20 pages will be translated to avoid API limits.")

    if st.button("🌐 Translate PDF", type="primary"):
        pages_to_translate = pages[:20]
        translated_parts = []
        progress = st.progress(0, text="Translating…")
        total = len(pages_to_translate)

        for i, page in enumerate(pages_to_translate):
            progress.progress((i + 1) / total, text=f"Page {page['page_num']}…")
            try:
                t = translate_text(page["text"][:3000], source_lang, target_lang)
                translated_parts.append(f"**Page {page['page_num']} ({page['filename']}):**\n{t}")
            except Exception as e:
                translated_parts.append(f"**Page {page['page_num']}:** [Translation error: {e}]")

        full_translation = "\n\n---\n\n".join(translated_parts)
        st.session_state["pdf_translation"] = full_translation
        progress.progress(1.0, text="Done!")

    if "pdf_translation" in st.session_state:
        st.subheader("PDF Translation")
        st.markdown(st.session_state["pdf_translation"])

        from src.utils.export import export_text_to_pdf
        pdf_bytes = export_text_to_pdf("PDF Translation", st.session_state["pdf_translation"])
        st.download_button(
            "⬇️ Download Translation as PDF",
            data=pdf_bytes,
            file_name="translation.pdf",
            mime="application/pdf",
        )
