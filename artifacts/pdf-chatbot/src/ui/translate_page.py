"""
Translation page — translate selected text or entire PDF content.
"""

import streamlit as st
import traceback
from src.ai.translator import translate_text, get_supported_languages
from src.pdf_processor.vectorstore import store_exists
from src.utils.export import export_text_to_pdf


def show_translate_page():
    st.header("🌐 Translation")

    languages = get_supported_languages()

    col1, col2 = st.columns(2)
    with col1:
        source_lang = st.selectbox("Source Language", languages, index=0, key="trans_src")
    with col2:
        target_lang = st.selectbox("Target Language", languages, index=1, key="trans_tgt")

    # Clear stale results if languages changed
    lang_key = f"{source_lang}→{target_lang}"
    if st.session_state.get("_last_lang_key") != lang_key:
        st.session_state.pop("translated_text", None)
        st.session_state.pop("pdf_translation", None)
        st.session_state["_last_lang_key"] = lang_key

    st.divider()

    tab_text, tab_pdf = st.tabs(["✏️ Translate Selected Text", "📄 Translate Entire PDF"])

    with tab_text:
        _translate_text_tab(source_lang, target_lang)

    with tab_pdf:
        _translate_pdf_tab(source_lang, target_lang)


def _translate_text_tab(source_lang: str, target_lang: str):
    text = st.text_area(
        "Enter text to translate",
        height=200,
        placeholder="Paste any text here and click Translate…",
        key="translate_input_text",
    )
    if st.button("🌐 Translate Text", type="primary", key="btn_translate_text"):
        if not text.strip():
            st.warning("Please enter some text to translate.")
        else:
            with st.spinner(f"Translating {source_lang} → {target_lang}…"):
                try:
                    result = translate_text(text, source_lang, target_lang)
                    st.session_state["translated_text"] = result
                except Exception as e:
                    st.error(f"Translation error: {e}")
                    with st.expander("Error details"):
                        st.code(traceback.format_exc())

    if "translated_text" in st.session_state:
        st.subheader(f"Translation ({target_lang})")
        translated = st.session_state["translated_text"]
        st.text_area(
            "Translated text",
            value=translated,
            height=200,
            disabled=True,
            key="translate_output_text",
        )
        st.download_button(
            "⬇️ Download Translation as PDF",
            data=export_text_to_pdf("Translation", translated),
            file_name="translation.pdf",
            mime="application/pdf",
            key="dl_text_translation_pdf",
        )


def _translate_pdf_tab(source_lang: str, target_lang: str):
    session_id = st.session_state.get("vector_session_id")
    if not session_id or not store_exists(session_id):
        st.warning("No PDFs indexed yet. Upload and process PDFs first.")
        return

    pages = st.session_state.get("all_pages", [])
    if not pages:
        st.warning("PDF pages not in session. Re-upload your PDFs first.")
        return

    max_pages = min(20, len(pages))
    st.markdown(f"**{len(pages)} pages** available. Translating first **{max_pages}** pages.")
    st.info("ℹ️ Translation is limited to 20 pages to avoid API rate limits.")

    if st.button("🌐 Translate PDF", type="primary", key="btn_translate_pdf"):
        pages_to_translate = pages[:max_pages]
        translated_parts = []
        progress = st.progress(0, text="Translating…")

        for i, page in enumerate(pages_to_translate):
            progress.progress((i + 1) / max_pages, text=f"Translating page {page['page_num']}…")
            try:
                t = translate_text(page["text"][:3000], source_lang, target_lang)
                translated_parts.append(
                    f"**Page {page['page_num']} — {page['filename']}**\n\n{t}"
                )
            except Exception as e:
                translated_parts.append(
                    f"**Page {page['page_num']}:** ⚠️ Translation error: {e}"
                )

        st.session_state["pdf_translation"] = "\n\n---\n\n".join(translated_parts)
        progress.progress(1.0, text="Done!")

    if "pdf_translation" in st.session_state:
        translation_text = st.session_state["pdf_translation"]
        st.subheader(f"Translated PDF ({target_lang})")
        st.markdown(translation_text)
        st.download_button(
            "⬇️ Download as PDF",
            data=export_text_to_pdf("PDF Translation", translation_text),
            file_name="pdf_translation.pdf",
            mime="application/pdf",
            key="dl_pdf_translation",
        )
