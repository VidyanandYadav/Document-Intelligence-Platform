"""
EKIS Streamlit Application — Main entry point.
Uses only native Streamlit components. No raw HTML content blocks.
CSS is injected only for style overrides, never for content.
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from utils.api import check_health

st.set_page_config(
    page_title="EKIS — Enterprise Knowledge Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS overrides only (no content) ──────────────────────────────
st.markdown("""
<style>
/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stSidebarNav"] { display: none !important; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0d1117 !important;
    border-right: 1px solid #1f2937 !important;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 15px rgba(99,102,241,0.35) !important;
    transition: all 0.2s !important;
}
.stButton > button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid #374151 !important;
    color: #9ca3af !important;
    border-radius: 10px !important;
}
.stButton > button[kind="secondary"]:hover {
    border-color: #6366f1 !important;
    color: #818cf8 !important;
}

/* Form submit button */
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 15px !important;
    box-shadow: 0 4px 15px rgba(99,102,241,0.35) !important;
}

/* Inputs */
.stTextInput > div > div > input {
    background: #1f2937 !important;
    border: 1px solid #374151 !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
}
.stTextInput > div > div > input:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.2) !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #111827 !important;
    border: 1px solid #1f2937 !important;
    border-radius: 12px !important;
    padding: 16px 20px !important;
}

/* Containers with border */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px !important;
    border-color: #1f2937 !important;
    background: #111827 !important;
}

/* Expanders */
details {
    background: #111827 !important;
    border: 1px solid #1f2937 !important;
    border-radius: 12px !important;
}

/* Selectbox */
[data-testid="stSelectbox"] > div > div {
    background: #1f2937 !important;
    border-color: #374151 !important;
    border-radius: 10px !important;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background: #111827 !important;
    border: 1px solid #1f2937 !important;
    border-radius: 12px !important;
}

/* File uploader */
[data-testid="stFileUploaderDropzone"] {
    background: #111827 !important;
    border: 2px dashed #374151 !important;
    border-radius: 12px !important;
}

/* Success / warning / error */
[data-testid="stAlert"] { border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────
for k, v in {
    "token": None, "user": None,
    "current_workspace": None, "current_conversation": None,
    "page": "login",
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────────
with st.sidebar:
    # Brand
    col_logo, col_name = st.columns([1, 3])
    with col_logo:
        st.image("https://img.icons8.com/fluency/96/brain.png", width=42)
    with col_name:
        st.markdown("### EKIS")
        st.caption("KNOWLEDGE INTELLIGENCE")

    st.divider()

    if st.session_state.token:
        user = st.session_state.user or {}
        role = user.get("role", "viewer")
        role_badge = {"admin": "🔴 Admin", "manager": "🟡 Manager", "viewer": "🟢 Viewer"}.get(role, role)

        with st.container(border=True):
            st.markdown(f"**{user.get('full_name', 'User')}**")
            st.caption(user.get("email", ""))
            st.caption(role_badge)

        st.divider()
        st.caption("NAVIGATION")

        nav = [
            ("💬", "Ask Questions",  "chat"),
            ("📁", "Workspaces",     "workspaces"),
            ("📄", "Documents",      "documents"),
            ("📊", "Compare Docs",   "compare"),
            ("🕓", "History",        "history"),
        ]
        if role == "admin":
            nav.append(("👥", "Users", "users"))

        for icon, label, key in nav:
            active = st.session_state.page == key
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if active else "secondary",
            ):
                st.session_state.page = key
                st.rerun()

        st.divider()
        if st.button("🚪  Sign Out", use_container_width=True, type="secondary"):
            st.session_state.clear()
            st.rerun()

        # Health
        health = check_health()
        if health.get("status") == "healthy":
            st.success("API Online", icon="🟢")
        else:
            st.error("API Offline", icon="🔴")

    else:
        st.info("Sign in to access EKIS.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Sign In", use_container_width=True, type="primary"):
                st.session_state.page = "login"
                st.rerun()
        with c2:
            if st.button("Register", use_container_width=True):
                st.session_state.page = "register"
                st.rerun()

# ── Routing ───────────────────────────────────────────────────────
page = st.session_state.page

if not st.session_state.token or page == "login":
    from pages.login import show; show()
elif page == "register":
    from pages.login import show_register; show_register()
elif page == "chat":
    from pages.chat import show; show()
elif page == "workspaces":
    from pages.workspaces import show; show()
elif page == "documents":
    from pages.documents import show; show()
elif page == "compare":
    from pages.compare import show; show()
elif page == "history":
    from pages.history import show; show()
elif page == "users":
    from pages.users import show; show()
else:
    st.session_state.page = "chat"
    st.rerun()
