"""
EKIS Streamlit Application — Main entry point.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from utils.api import check_health

# ------------------------------------------------------------------ #
#  Page config — MUST be first Streamlit call                         #
# ------------------------------------------------------------------ #
st.set_page_config(
    page_title="EKIS — Enterprise Knowledge Intelligence System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ #
#  Global CSS — professional dark theme with custom styling           #
# ------------------------------------------------------------------ #
st.markdown("""
<style>
/* ── Hide Streamlit default elements ── */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }

/* Hide the default pages navigation Streamlit auto-generates */
[data-testid="stSidebarNav"] { display: none !important; }

/* ── Root variables ── */
:root {
    --primary:       #6366f1;
    --primary-light: #818cf8;
    --primary-dark:  #4f46e5;
    --accent:        #10b981;
    --danger:        #ef4444;
    --warning:       #f59e0b;
    --bg-dark:       #0f1117;
    --bg-card:       #1e2130;
    --bg-sidebar:    #161b2e;
    --text-primary:  #f1f5f9;
    --text-muted:    #94a3b8;
    --border:        #2d3561;
    --radius:        12px;
}

/* ── App background ── */
.stApp {
    background: linear-gradient(135deg, #0f1117 0%, #161b2e 100%);
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--bg-sidebar) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] .stMarkdown { color: var(--text-primary); }

/* ── Sidebar brand area ── */
.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 0 20px 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
}
.sidebar-brand-title {
    font-size: 22px;
    font-weight: 800;
    background: linear-gradient(135deg, #6366f1, #10b981);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.5px;
}
.sidebar-brand-sub {
    font-size: 10px;
    color: var(--text-muted);
    letter-spacing: 1px;
    text-transform: uppercase;
}

/* ── Nav buttons ── */
.stButton > button {
    border-radius: 10px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
    border: 1px solid transparent !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--primary), var(--primary-dark)) !important;
    color: white !important;
    box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3) !important;
}
.stButton > button[kind="secondary"] {
    background: transparent !important;
    color: var(--text-muted) !important;
    border: 1px solid var(--border) !important;
}
.stButton > button[kind="secondary"]:hover {
    background: rgba(99,102,241,0.08) !important;
    color: var(--primary-light) !important;
    border-color: var(--primary) !important;
}

/* ── Cards / containers ── */
[data-testid="stVerticalBlock"] > [data-testid="stVerticalBlock"] {
    background: var(--bg-card);
    border-radius: var(--radius);
    border: 1px solid var(--border);
}
div[data-testid="stHorizontalBlock"] { gap: 16px; }

/* ── Metric cards ── */
[data-testid="stMetric"] {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 20px;
}
[data-testid="stMetricLabel"] { color: var(--text-muted) !important; font-size: 13px; }
[data-testid="stMetricValue"] { color: var(--text-primary) !important; font-size: 28px; font-weight: 700; }

/* ── Page titles ── */
h1 { 
    color: var(--text-primary) !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px;
}
h2, h3 { 
    color: var(--text-primary) !important;
    font-weight: 700 !important;
}

/* ── Input fields ── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] select {
    background: #1a1f35 !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.2) !important;
}

/* ── Chat messages ── */
[data-testid="stChatMessage"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    margin: 8px 0 !important;
}

/* ── Expanders ── */
[data-testid="stExpander"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
}
[data-testid="stExpander"] summary {
    color: var(--text-primary) !important;
    font-weight: 500 !important;
}

/* ── Alerts ── */
[data-testid="stAlert"] { border-radius: 10px !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: var(--bg-card) !important;
    border: 2px dashed var(--border) !important;
    border-radius: var(--radius) !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--primary) !important;
}

/* ── Divider ── */
hr { border-color: var(--border) !important; opacity: 0.5; }

/* ── Success / warning / error ── */
.stSuccess { background: rgba(16,185,129,0.1) !important; border-left: 4px solid var(--accent) !important; }
.stWarning { background: rgba(245,158,11,0.1) !important; border-left: 4px solid var(--warning) !important; }
.stError   { background: rgba(239,68,68,0.1)  !important; border-left: 4px solid var(--danger)  !important; }

/* ── Spinner ── */
.stSpinner > div { border-top-color: var(--primary) !important; }

/* ── Badge style for status ── */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.3px;
}
.badge-success { background: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3); }
.badge-warning { background: rgba(245,158,11,0.15); color: #f59e0b; border: 1px solid rgba(245,158,11,0.3); }
.badge-danger  { background: rgba(239,68,68,0.15);  color: #ef4444; border: 1px solid rgba(239,68,68,0.3); }
.badge-info    { background: rgba(99,102,241,0.15);  color: #818cf8; border: 1px solid rgba(99,102,241,0.3); }

/* ── User card in sidebar ── */
.user-card {
    background: rgba(99,102,241,0.08);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 16px;
}
.user-card .name  { font-weight: 700; color: var(--text-primary); font-size: 14px; }
.user-card .email { color: var(--text-muted); font-size: 11px; margin-top: 2px; }
.user-card .role  { 
    display: inline-block; margin-top: 6px;
    padding: 2px 8px; border-radius: 20px; font-size: 10px; font-weight: 700;
    letter-spacing: 1px; text-transform: uppercase;
    background: rgba(99,102,241,0.2); color: var(--primary-light);
}

/* ── Health indicator ── */
.health-dot {
    display: inline-block; width: 8px; height: 8px;
    border-radius: 50%; margin-right: 6px;
}
.health-online  { background: #10b981; box-shadow: 0 0 6px #10b981; }
.health-offline { background: #ef4444; box-shadow: 0 0 6px #ef4444; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ #
#  Session state                                                       #
# ------------------------------------------------------------------ #
for key, val in {
    "token": None, "user": None,
    "current_workspace": None, "current_conversation": None,
    "page": "login",
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ------------------------------------------------------------------ #
#  Sidebar                                                             #
# ------------------------------------------------------------------ #
with st.sidebar:
    # Brand
    st.markdown("""
    <div class="sidebar-brand">
        <span style="font-size:32px">🧠</span>
        <div>
            <div class="sidebar-brand-title">EKIS</div>
            <div class="sidebar-brand-sub">Knowledge Intelligence</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.token:
        user = st.session_state.user or {}
        role = user.get("role", "viewer")
        role_icon = {"admin": "🔴", "manager": "🟡", "viewer": "🟢"}.get(role, "⚪")

        # User card
        st.markdown(f"""
        <div class="user-card">
            <div class="name">👤 {user.get('full_name', 'User')}</div>
            <div class="email">{user.get('email', '')}</div>
            <div class="role">{role_icon} {role.title()}</div>
        </div>
        """, unsafe_allow_html=True)

        # Navigation
        st.markdown("<p style='color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:8px'>Navigation</p>", unsafe_allow_html=True)

        nav_items = [
            ("💬", "Ask Questions",   "chat"),
            ("📁", "Workspaces",      "workspaces"),
            ("📄", "Documents",       "documents"),
            ("📊", "Compare Docs",    "compare"),
            ("🕓", "History",         "history"),
        ]
        if role == "admin":
            nav_items.append(("👥", "Users", "users"))

        for icon, label, page_key in nav_items:
            is_active = st.session_state.page == page_key
            btn_type = "primary" if is_active else "secondary"
            full_label = f"{icon}  {label}"
            if st.button(full_label, key=f"nav_{page_key}",
                         use_container_width=True, type=btn_type):
                st.session_state.page = page_key
                st.rerun()

        st.divider()
        if st.button("🚪  Sign Out", use_container_width=True, type="secondary"):
            st.session_state.clear()
            st.rerun()

        # Health status
        st.divider()
        health = check_health()
        online = health.get("status") == "healthy"
        dot_class = "health-online" if online else "health-offline"
        status_text = "API Online" if online else "API Offline"
        status_color = "#10b981" if online else "#ef4444"
        st.markdown(f"""
        <div style="display:flex;align-items:center;padding:4px 0">
            <span class="health-dot {dot_class}"></span>
            <span style="font-size:12px;color:{status_color};font-weight:600">{status_text}</span>
        </div>
        <div style="font-size:10px;color:#475569;margin-top:2px">v{health.get('version','1.0.0')}</div>
        """, unsafe_allow_html=True)

    else:
        st.markdown("<p style='color:#94a3b8;font-size:13px;margin-bottom:16px'>Sign in to access your knowledge base.</p>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Sign In", use_container_width=True, type="primary"):
                st.session_state.page = "login"
                st.rerun()
        with col2:
            if st.button("Register", use_container_width=True, type="secondary"):
                st.session_state.page = "register"
                st.rerun()

# ------------------------------------------------------------------ #
#  Page routing                                                        #
# ------------------------------------------------------------------ #
page = st.session_state.page

if not st.session_state.token or page == "login":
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
