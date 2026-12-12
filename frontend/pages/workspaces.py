"""Workspace management page — professional redesign."""

import streamlit as st
from utils.api import get_workspaces, create_workspace, delete_workspace
from utils.helpers import require_login, format_datetime


def show():
    require_login()

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">📁 Workspaces</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            Organise your documents into workspaces and query them together.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Create workspace card
    st.markdown("""
    <div style="background:#1e2130; border:1px solid #2d3561; border-radius:14px;
                padding:24px 28px; margin-bottom:28px;">
        <h3 style="color:#f1f5f9; font-size:16px; margin:0 0 16px 0; font-weight:700;">
            ➕ Create New Workspace
        </h3>
    """, unsafe_allow_html=True)

    with st.form("create_ws_form"):
        c1, c2 = st.columns([3, 1])
        with c1:
            name = st.text_input("Workspace Name", placeholder="e.g. Q4 Research Papers")
        with c2:
            is_public = st.checkbox("Public", value=False, help="Visible to all users")
        description = st.text_area("Description", placeholder="Optional — describe the purpose of this workspace", height=72)
        if st.form_submit_button("Create Workspace", type="primary"):
            if not name.strip():
                st.error("Workspace name is required.")
            else:
                result = create_workspace(name.strip(), description.strip(), is_public)
                if result:
                    st.success(f"✅ Workspace **{result['name']}** created successfully!")
                    st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    # List workspaces
    workspaces = get_workspaces()
    if not workspaces:
        st.markdown("""
        <div style="text-align:center; padding:60px; background:#1e2130;
                    border:1px dashed #2d3561; border-radius:14px;">
            <div style="font-size:40px">📂</div>
            <p style="color:#64748b; margin:12px 0 0 0;">No workspaces yet. Create your first one above.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"""
    <p style="color:#94a3b8; font-size:11px; font-weight:600;
              letter-spacing:1.5px; text-transform:uppercase; margin-bottom:16px;">
        {len(workspaces)} Workspace{'s' if len(workspaces) != 1 else ''}
    </p>
    """, unsafe_allow_html=True)

    cols = st.columns(3)
    for i, ws in enumerate(workspaces):
        with cols[i % 3]:
            visibility = "🌐 Public" if ws.get("is_public") else "🔒 Private"
            st.markdown(f"""
            <div style="background:#1e2130; border:1px solid #2d3561; border-radius:14px;
                        padding:22px; margin-bottom:16px; height:170px;">
                <div style="font-size:24px; margin-bottom:10px;">📁</div>
                <div style="font-weight:700; color:#f1f5f9; font-size:15px;
                            white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                    {ws['name']}
                </div>
                <div style="color:#64748b; font-size:12px; margin:4px 0 12px 0;
                            overflow:hidden; height:34px;">
                    {ws.get('description') or 'No description'}
                </div>
                <div style="display:flex; gap:8px; align-items:center;">
                    <span style="font-size:11px; color:#475569;">{visibility}</span>
                    <span style="font-size:11px; color:#334155;">·</span>
                    <span style="font-size:11px; color:#475569;">{format_datetime(ws.get('created_at',''))}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            with b1:
                if st.button("📄 Docs", key=f"docs_{ws['id']}", use_container_width=True, type="primary"):
                    st.session_state.current_workspace = ws
                    st.session_state.page = "documents"
                    st.rerun()
            with b2:
                if st.button("💬 Chat", key=f"chat_{ws['id']}", use_container_width=True):
                    st.session_state.current_workspace = ws
                    st.session_state.page = "chat"
                    st.rerun()
