"""UI helper utilities shared across all Streamlit pages."""

import streamlit as st
from datetime import datetime


def format_file_size(bytes_size) -> str:
    if not bytes_size:
        return "Unknown"
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    return f"{bytes_size / (1024 * 1024):.1f} MB"


def format_datetime(dt_str: str) -> str:
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y, %H:%M")
    except Exception:
        return dt_str


def require_login():
    if not st.session_state.get("token"):
        st.markdown("""
        <div style="text-align:center; padding:80px 20px; background:#1e2130;
                    border:1px solid #2d3561; border-radius:16px; margin-top:40px;">
            <div style="font-size:48px; margin-bottom:16px;">🔐</div>
            <h3 style="color:#f1f5f9; margin:0 0 8px 0;">Authentication Required</h3>
            <p style="color:#64748b; margin:0 0 24px 0;">Please sign in to access this page.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Sign In", type="primary"):
            st.session_state.page = "login"
            st.rerun()
        st.stop()


def show_source_citation(source: dict, index: int):
    """Render a single source citation card."""
    score = source.get("relevance_score", 0)
    score_pct = int(score * 100)

    if score_pct >= 70:
        score_color = "#10b981"
        score_bg    = "rgba(16,185,129,0.1)"
    elif score_pct >= 40:
        score_color = "#f59e0b"
        score_bg    = "rgba(245,158,11,0.1)"
    else:
        score_color = "#ef4444"
        score_bg    = "rgba(239,68,68,0.1)"

    filename = source.get("filename", "Unknown")
    page     = source.get("page_number", "?")
    excerpt  = source.get("excerpt", "")
    ext      = filename.rsplit(".", 1)[-1].upper() if "." in filename else ""
    icon     = {"PDF": "📕", "DOCX": "📘", "TXT": "📄"}.get(ext, "📄")

    st.markdown(f"""
    <div style="background:#1a1f35; border:1px solid #2d3561; border-radius:10px;
                padding:14px 16px; margin-bottom:8px;">
        <div style="display:flex; align-items:center; justify-content:space-between;
                    margin-bottom:8px;">
            <div style="display:flex; align-items:center; gap:8px;">
                <span style="font-size:16px">{icon}</span>
                <span style="font-weight:600; color:#f1f5f9; font-size:13px">{filename}</span>
                <span style="color:#475569; font-size:12px">— Page {page}</span>
            </div>
            <span style="background:{score_bg}; color:{score_color};
                         border:1px solid {score_color}40;
                         padding:2px 8px; border-radius:20px;
                         font-size:11px; font-weight:700;">
                {score_pct}% match
            </span>
        </div>
        <div style="color:#94a3b8; font-size:12px; line-height:1.6;
                    border-left:3px solid {score_color}40; padding-left:10px;
                    font-style:italic;">
            {excerpt}
        </div>
    </div>
    """, unsafe_allow_html=True)
