"""
Sidebar navigation component.
"""

import streamlit as st


PAGES = {
    "📊 Dashboard": "dashboard",
    "📤 Upload PDFs": "upload",
    "💬 Chat": "chat",
    "📝 Summary": "summary",
    "🔍 Search": "search",
    "🌐 Translate": "translate",
    "⬇️ Export": "export",
}


def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style='text-align:center; padding: 1rem 0;'>
            <h2 style='color:#7C3AED; margin:0;'>📄 PDF ChatBot</h2>
            <p style='color:#94a3b8; font-size:0.85rem; margin:0;'>AI Document Assistant</p>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # User info
        user = st.session_state.get("user", {})
        st.markdown(f"👤 **{user.get('username', 'User')}**")
        st.markdown(f"<small style='color:#94a3b8;'>{user.get('email', '')}</small>", unsafe_allow_html=True)

        st.divider()

        # Navigation
        st.markdown("**Navigation**")
        current = st.session_state.get("page", "dashboard")

        for label, key in PAGES.items():
            is_active = current == key
            if st.button(
                label,
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.page = key
                st.rerun()

        st.divider()

        # Session status
        session_id = st.session_state.get("vector_session_id")
        pages_loaded = len(st.session_state.get("all_pages", []))
        if session_id and pages_loaded > 0:
            st.success(f"✅ {pages_loaded} pages indexed")
        else:
            st.info("No PDFs indexed yet")

        st.divider()

        # Logout
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
