# PDF ChatBot

An AI-powered PDF chatbot that lets users upload PDFs and have intelligent conversations with their content using Google Gemini.

## Run & Operate

- `streamlit run artifacts/pdf-chatbot/app.py --server.port 19343` — run the Streamlit app
- `pnpm --filter @workspace/api-server run dev` — run the API server (port 5000)
- Required env: `GOOGLE_API_KEY` — Google Gemini API key

## Stack

- **Frontend/Backend**: Python + Streamlit (dark theme)
- **AI**: Google Gemini 1.5 Flash (chat) + text-embedding-004 (embeddings)
- **Vector Search**: Numpy cosine similarity (no faiss/sentence-transformers needed)
- **PDF Processing**: PyMuPDF (fitz)
- **Database**: SQLite via SQLAlchemy ORM
- **Auth**: bcrypt password hashing
- **Translation**: deep-translator (Google Translate backend)
- **Export**: ReportLab (PDF) + python-docx (DOCX)
- pnpm workspaces, Node.js 24, TypeScript 5.9 (monorepo shell)

## Where things live

- `artifacts/pdf-chatbot/app.py` — main Streamlit entry point
- `artifacts/pdf-chatbot/src/auth/database.py` — SQLAlchemy models + auth helpers
- `artifacts/pdf-chatbot/src/pdf_processor/extractor.py` — PDF text extraction + chunking
- `artifacts/pdf-chatbot/src/pdf_processor/vectorstore.py` — numpy vector store (cosine similarity)
- `artifacts/pdf-chatbot/src/ai/embeddings.py` — Gemini text-embedding-004
- `artifacts/pdf-chatbot/src/ai/chatbot.py` — Gemini 1.5 Flash Q&A + summaries
- `artifacts/pdf-chatbot/src/ai/translator.py` — multi-language translation
- `artifacts/pdf-chatbot/src/utils/export.py` — PDF/DOCX export
- `artifacts/pdf-chatbot/src/ui/` — all Streamlit page components
- `artifacts/pdf-chatbot/data/` — SQLite DB + vector stores (gitignored)
- `artifacts/pdf-chatbot/.streamlit/config.toml` — Streamlit server + dark theme config

## Architecture decisions

- **Gemini embeddings over sentence-transformers**: avoids ~2GB disk install; uses the same API key already needed for chat.
- **Numpy vector store over FAISS**: faiss-cpu exceeded disk quota; numpy cosine similarity is sufficient for typical PDF workloads (hundreds of chunks).
- **SQLite over PostgreSQL**: self-contained, zero-config; appropriate for a single-user PDF tool.
- **Page-level chunking with word overlap**: balances context richness vs. embedding cost.
- **Session-scoped vector stores**: each user session gets its own pickle file; avoids cross-user contamination.

## Product

- **User Authentication**: signup/login with bcrypt, SQLite persistence
- **PDF Upload**: multi-file drag-and-drop, page extraction, chunk indexing
- **AI Chat**: semantic search → Gemini answers with page citations and confidence scores
- **AI Summary**: short / detailed / bullet-point / chapter-wise summaries
- **Keyword Search**: full-text search across all pages with highlighted snippets
- **Translation**: English ↔ Hindi (+ French, Spanish, German, Arabic, Chinese, Japanese)
- **Export**: chat history and summaries as PDF or DOCX
- **Dashboard**: stats (PDFs, pages, questions, storage) + quick-start guide

## User preferences

_Populate as you build — explicit user instructions worth remembering across sessions._

## Gotchas

- Vector stores are session-scoped and stored in `data/vector_stores/`. They persist between server restarts.
- Gemini embedding API has a batch limit of 100 texts; the embedder batches automatically.
- Large PDFs (>50 pages) may take 30–60s to embed due to API round-trips.
- Translation is limited to first 20 pages to avoid API rate limits.
- `pip cache purge` freed 3.5GB when disk was full — run if installing new packages fails.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details
