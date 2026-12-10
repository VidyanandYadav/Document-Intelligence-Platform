"""
EKIS Streamlit Application — Main entry point.

Run with:
    streamlit run frontend/app.py

This file sets up the page config, session state, navigation sidebar,
and routes to the correct page based on login status.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from utils.api import check_health, get_current_user

# ------------------------------------------------------------------ #
#  Page configuration — must be the first Streamlit call              #
# ------------------------------------------------------------------ #
st.set_page_config(
    page_title="EKIS — Enterprise Knowledge Intelligence System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ #
#  Session state initialisation                                        #
# ------------------------------------------------------------------ #
defaults = {
    "token": None,
    "user": None,
    "current_workspace": None,
    "current_conversation": None,
    "page": "login",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ------------------------------------------------------------------ #
#  Sidebar navigation                                                  #
# ------------------------------------------------------------------ #
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/brain.png", width=60)
    st.title("EKIS")
    st.caption("Enterprise Knowledge Intelligence System")
    st.divider()

    if st.session_state.token:
        user = st.session_state.user or {}
        st.markdown(f"👤 **{user.get('full_name', 'User')}**")
        st.caption(f"{user.get('email', '')} · {user.get('role', '').title()}")
        st.divider()

        # Navigation buttons
        pages = {
            "💬 Ask Questions": "chat",
            "📁 My Workspaces": "workspaces",
            "📄 Documents": "documents",
            "📊 Compare Docs": "compare",
            "🕓 History": "history",
        }
        if user.get("role") == "admin":
            pages["👥 Users"] = "users"

        for label, page_key in pages.items():
            if st.button(label, use_container_width=True,
                         type="primary" if st.session_state.page == page_key else "secondary"):
                st.session_state.page = page_key
                st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.clear()
            st.rerun()

        # Backend health indicator
        health = check_health()
        if health.get("status") == "healthy":
            st.success("🟢 Backend online", icon=None)
        else:
            st.error("🔴 Backend offline")

    else:
        st.info("Please log in to continue.")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Login", use_container_width=True, type="primary"):
                st.session_state.page = "login"
                st.rerun()
        with col2:
            if st.button("Register", use_container_width=True):
                st.session_state.page = "register"
                st.rerun()

# ------------------------------------------------------------------ #
#  Route to pages                                                      #
# ------------------------------------------------------------------ #
page = st.session_state.page

if page == "login" or not st.session_state.token:
    from pages.login import show
    show()
elif page == "register":
    from pages.login import show_register
    show_register()
elif page == "chat":
    from pages.chat import show
    show()
elif page == "workspaces":
    from pages.workspaces import show
    show()
elif page == "documents":
    from pages.documents import show
    show()
elif page == "compare":
    from pages.compare import show
    show()
elif page == "history":
    from pages.history import show
    show()
elif page == "users":
    from pages.users import show
    show()
else:
    st.session_state.page = "chat"
    st.rerun()
