"""
Login and Signup UI pages.
After a successful signup the user is automatically logged in — no extra click needed.
"""

import streamlit as st
from src.auth.database import authenticate_user, create_user, get_user_by_username, get_user_by_email


def show_auth_page():
    """Render the authentication page with Login / Signup tabs."""
    st.markdown("""
    <div style='text-align:center; padding: 2rem 0 1rem 0;'>
        <h1 style='font-size:2.5rem; color:#7C3AED;'>📄 PDF ChatBot</h1>
        <p style='color:#94a3b8; font-size:1.1rem;'>AI-powered conversations with your documents</p>
    </div>
    """, unsafe_allow_html=True)

    tab_login, tab_signup = st.tabs(["🔐 Login", "📝 Sign Up"])

    with tab_login:
        _login_form()

    with tab_signup:
        _signup_form()


def _login_form():
    st.subheader("Welcome back")
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Login", use_container_width=True, type="primary")

        if submitted:
            if not username or not password:
                st.error("Please fill in all fields.")
                return
            user = authenticate_user(username, password)
            if user:
                _set_session(user)
                st.rerun()
            else:
                st.error("Invalid username or password.")


def _signup_form():
    st.subheader("Create account")
    with st.form("signup_form", clear_on_submit=True):
        username = st.text_input("Username", placeholder="Choose a username")
        email = st.text_input("Email", placeholder="your@email.com")
        password = st.text_input("Password", type="password", placeholder="Min 6 characters")
        confirm = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
        submitted = st.form_submit_button("Create Account", use_container_width=True, type="primary")

        if submitted:
            if not all([username, email, password, confirm]):
                st.error("Please fill in all fields.")
                return
            if len(password) < 6:
                st.error("Password must be at least 6 characters.")
                return
            if password != confirm:
                st.error("Passwords do not match.")
                return
            if get_user_by_username(username):
                st.error("Username already taken.")
                return
            if get_user_by_email(email):
                st.error("Email already registered.")
                return

            user, err = create_user(username, email, password)
            if err:
                st.error(f"Registration failed: {err}")
            else:
                # Auto-login immediately after signup — no second click required
                _set_session(user)
                st.rerun()


def _set_session(user):
    """Store user info in session state and mark as authenticated."""
    st.session_state.user = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
    }
    st.session_state.authenticated = True
