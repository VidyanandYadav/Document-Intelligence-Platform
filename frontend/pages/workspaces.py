"""Workspace management page."""

import streamlit as st
from utils.api import get_workspaces, create_workspace, delete_workspace
from utils.helpers import require_login, format_datetime


def show():
    require_login()
    st.title("📁 My Workspaces")
    st.caption("Workspaces are collections of documents you can query together.")
    st.divider()

    # --- Create new workspace ---
    with st.expander("➕ Create New Workspace", expanded=False):
        with st.form("create_ws_form"):
            name = st.text_input("Workspace Name", placeholder="e.g. Q4 Research Papers")
            description = st.text_area("Description (optional)", height=80)
            is_public = st.checkbox("Public (visible to all users)")
            if st.form_submit_button("Create Workspace", type="primary"):
                if not name.strip():
                    st.error("Workspace name is required.")
                else:
                    result = create_workspace(name.strip(), description.strip(), is_public)
                    if result:
                        st.success(f"Workspace **{result['name']}** created!")
                        st.rerun()

    st.divider()

    # --- List workspaces ---
    workspaces = get_workspaces()

    if not workspaces:
        st.info("No workspaces yet. Create your first one above.")
        return

    st.subheader(f"{len(workspaces)} Workspace{'s' if len(workspaces) != 1 else ''}")

    for ws in workspaces:
        with st.container(border=True):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.markdown(f"### 📁 {ws['name']}")
                if ws.get("description"):
                    st.caption(ws["description"])
                st.caption(f"Created {format_datetime(ws.get('created_at', ''))} · "
                           f"{'🌐 Public' if ws.get('is_public') else '🔒 Private'}")
            with col2:
                if st.button("Open", key=f"open_{ws['id']}", use_container_width=True, type="primary"):
                    st.session_state.current_workspace = ws
                    st.session_state.page = "documents"
                    st.rerun()
            with col3:
                if st.button("Chat", key=f"chat_{ws['id']}", use_container_width=True):
                    st.session_state.current_workspace = ws
                    st.session_state.page = "chat"
                    st.rerun()
