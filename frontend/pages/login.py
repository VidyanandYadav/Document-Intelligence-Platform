"""
Login page — pure native Streamlit components only.
No st.markdown HTML content blocks.
"""

import streamlit as st
from utils.api import login, register, get_current_user


def show():
    # Center the form
    _, center, _ = st.columns([1, 2, 1])

    with center:
        # Logo + title
        st.image("https://img.icons8.com/fluency/96/brain.png", width=64)
        st.title("Welcome to EKIS")
        st.markdown(
            "**Enterprise Knowledge Intelligence System** — "
            "Ask questions across your documents, get AI answers with exact citations."
        )
        st.divider()

        # Feature highlights using native columns
        c1, c2 = st.columns(2)
        with c1:
            st.info("💬 **Multi-Document Q&A**\nAsk questions across all documents at once")
            st.info("📊 **Document Comparison**\nCompare findings across research papers")
        with c2:
            st.info("🎯 **Cited Answers**\nEvery answer cites the exact page number")
            st.info("🔒 **Role-Based Access**\nAdmin, Manager and Viewer levels")

        st.divider()
        st.subheader("Sign In")

        with st.form("login_form", clear_on_submit=False):
            email    = st.text_input("Email Address", placeholder="you@company.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            st.write("")
            submitted = st.form_submit_button(
                "Sign In  →",
                use_container_width=True,
                type="primary",
            )

        st.write("")
        st.caption("Don't have an account?")
        if st.button("Create Account", use_container_width=True, type="secondary"):
            st.session_state.page = "register"
            st.rerun()

    if submitted:
        if not email or not password:
            st.error("Please enter both email and password.")
        else:
            with st.spinner("Signing in..."):
                result = login(email, password)
            if result:
                st.session_state.token = result["access_token"]
                user = get_current_user()
                if user:
                    st.session_state.user = user
                    st.session_state.page = "chat"
                    st.rerun()


def show_register():
    _, center, _ = st.columns([1, 2, 1])

    with center:
        st.image("https://img.icons8.com/fluency/96/brain.png", width=64)
        st.title("Create Account")
        st.caption("Join EKIS to manage your documents intelligently.")
        st.divider()

        with st.form("register_form", clear_on_submit=False):
            full_name = st.text_input("Full Name",       placeholder="John Smith")
            email     = st.text_input("Email Address",   placeholder="you@company.com")
            password  = st.text_input("Password",        type="password", placeholder="Min. 8 characters")
            confirm   = st.text_input("Confirm Password",type="password", placeholder="Re-enter password")
            submitted = st.form_submit_button(
                "Create Account  →",
                use_container_width=True,
                type="primary",
            )

        if st.button("← Back to Sign In", use_container_width=True, type="secondary"):
            st.session_state.page = "login"
            st.rerun()

    if submitted:
        if not all([full_name, email, password, confirm]):
            st.error("All fields are required.")
        elif password != confirm:
            st.error("Passwords do not match.")
        elif len(password) < 8:
            st.error("Password must be at least 8 characters.")
        else:
            with st.spinner("Creating your account..."):
                result = register(email, full_name, password)
            if result:
                st.success("✅ Account created! Please sign in.")
                st.session_state.page = "login"
                st.rerun()
