"""Login and registration page."""

import streamlit as st
from utils.api import login, register, get_current_user


def show():
    st.title("🧠 EKIS — Enterprise Knowledge Intelligence System")
    st.markdown("*AI-powered document intelligence. Ask questions, get cited answers.*")
    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.subheader("Sign In")
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True, type="primary")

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
                        st.success(f"Welcome back, {user['full_name']}!")
                        st.rerun()

        st.divider()
        st.caption("Don't have an account?")
        if st.button("Create Account", use_container_width=True):
            st.session_state.page = "register"
            st.rerun()


def show_register():
    st.title("Create Account")
    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password",
                                     help="Minimum 8 characters")
            confirm = st.text_input("Confirm Password", type="password")
            submitted = st.form_submit_button("Create Account", use_container_width=True, type="primary")

        if submitted:
            if not all([full_name, email, password, confirm]):
                st.error("All fields are required.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif len(password) < 8:
                st.error("Password must be at least 8 characters.")
            else:
                with st.spinner("Creating account..."):
                    result = register(email, full_name, password)
                if result:
                    st.success("Account created! Please log in.")
                    st.session_state.page = "login"
                    st.rerun()

        if st.button("Back to Login"):
            st.session_state.page = "login"
            st.rerun()
