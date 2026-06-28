"""
PDF ChatBot — Main Streamlit entry point.
Handles routing between pages based on sidebar navigation.
"""

import sys
import os

# Ensure src/ is importable
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st

# ── Page config (must be first Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title="PDF ChatBot",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Initialise database ────────────────────────────────────────────────────────
from src.auth.database import init_db
init_db()

# ── Session defaults ───────────────────────────────────────────────────────────
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "page" not in st.session_state:
    st.session_state.page = "dashboard"

# ── Auth gate ──────────────────────────────────────────────────────────────────
if not st.session_state.authenticated:
    from src.ui.auth_page import show_auth_page
    show_auth_page()
    st.stop()

# ── Sidebar (always shown when authenticated) ──────────────────────────────────
from src.ui.sidebar import render_sidebar
render_sidebar()

# ── Page routing ───────────────────────────────────────────────────────────────
page = st.session_state.get("page", "dashboard")

if page == "dashboard":
    from src.ui.dashboard_page import show_dashboard_page
    show_dashboard_page()

elif page == "upload":
    from src.ui.upload_page import show_upload_page
    show_upload_page()

elif page == "chat":
    from src.ui.chat_page import show_chat_page
    show_chat_page()

elif page == "summary":
    from src.ui.summary_page import show_summary_page
    show_summary_page()

elif page == "search":
    from src.ui.search_page import show_search_page
    show_search_page()

elif page == "translate":
    from src.ui.translate_page import show_translate_page
    show_translate_page()

elif page == "export":
    from src.ui.export_page import show_export_page
    show_export_page()

else:
    st.error(f"Unknown page: {page}")
