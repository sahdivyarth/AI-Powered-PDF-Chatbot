"""
Translation utilities using deep-translator (Google Translate backend).
Supports English ↔ Hindi and chunk-based translation for large texts.
"""

from deep_translator import GoogleTranslator


LANGUAGE_MAP = {
    "English": "en",
    "Hindi": "hi",
    "French": "fr",
    "Spanish": "es",
    "German": "de",
    "Arabic": "ar",
    "Chinese (Simplified)": "zh-CN",
    "Japanese": "ja",
}

# Google Translate has a ~5000-char limit per request
CHUNK_SIZE = 4500


def _split_text(text: str, size: int = CHUNK_SIZE):
    """Split text into chunks that fit within the API limit."""
    return [text[i: i + size] for i in range(0, len(text), size)]


def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translate text between languages.
    Handles long texts by splitting into chunks.
    """
    src_code = LANGUAGE_MAP.get(source_lang, "auto")
    tgt_code = LANGUAGE_MAP.get(target_lang, "en")

    if src_code == tgt_code:
        return text

    chunks = _split_text(text)
    translated_chunks = []
    for chunk in chunks:
        translator = GoogleTranslator(source=src_code, target=tgt_code)
        translated_chunks.append(translator.translate(chunk))
    return " ".join(translated_chunks)


def get_supported_languages() -> list:
    return list(LANGUAGE_MAP.keys())
