"""
UI helper utilities shared across all Streamlit pages.
"""

import streamlit as st
from datetime import datetime


def format_file_size(bytes_size: int) -> str:
    """Convert bytes to human-readable string."""
    if bytes_size is None:
        return "Unknown"
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    else:
        return f"{bytes_size / (1024 * 1024):.1f} MB"


def format_datetime(dt_str: str) -> str:
    """Format ISO datetime string to readable format."""
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y, %H:%M")
    except Exception:
        return dt_str


def show_processing_status(doc: dict):
    """Show a coloured status badge for a document."""
    if doc.get("is_processed"):
        st.success("✅ Processed", icon=None)
    elif doc.get("processing_error"):
        st.error(f"❌ Failed: {doc['processing_error'][:80]}")
    else:
        st.warning("⏳ Processing...")


def require_login():
    """Redirect to login page if user is not authenticated."""
    if not st.session_state.get("token"):
        st.warning("Please log in to access this page.")
        st.stop()


def show_source_citation(source: dict, index: int):
    """Render a single source citation card."""
    score_pct = int(source.get("relevance_score", 0) * 100)
    score_color = "green" if score_pct >= 70 else "orange" if score_pct >= 40 else "red"

    with st.expander(
        f"📄 {source.get('filename', 'Unknown')} — Page {source.get('page_number', '?')} "
        f"(:{score_color}[{score_pct}% match])",
        expanded=False
    ):
        st.caption(f"Chunk {source.get('chunk_index', 0)} · "
                   f"Relevance: {source.get('relevance_score', 0):.4f}")
        st.markdown(f"> {source.get('excerpt', '')}")
