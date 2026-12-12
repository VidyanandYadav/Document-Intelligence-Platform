"""Document management page — professional redesign."""

import streamlit as st
from utils.api import (
    get_workspaces, get_documents, upload_document,
    delete_document, get_document_summary,
)
from utils.helpers import require_login, format_file_size, format_datetime


def show():
    require_login()

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">📄 Documents</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            Upload and manage documents across your workspaces.
        </p>
    </div>
    """, unsafe_allow_html=True)

    workspaces = get_workspaces()
    if not workspaces:
        st.info("Create a workspace first before uploading documents.")
        if st.button("➕  Create Workspace", type="primary"):
            st.session_state.page = "workspaces"
            st.rerun()
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_name = (
        current_ws["name"]
        if current_ws and current_ws.get("name") in ws_names
        else list(ws_names.keys())[0]
    )

    selected_name = st.selectbox("Select Workspace", list(ws_names.keys()),
                                  index=list(ws_names.keys()).index(default_name))
    ws = ws_names[selected_name]
    st.session_state.current_workspace = ws
    st.divider()

    # Upload section
    st.markdown("""
    <div style="background:#1e2130; border:1px solid #2d3561; border-radius:14px;
                padding:24px 28px; margin-bottom:28px;">
        <h3 style="color:#f1f5f9; font-size:16px; margin:0 0 16px 0; font-weight:700;">
            📤 Upload Document
        </h3>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Drop a file here or click to browse",
        type=["pdf", "docx", "txt"],
        label_visibility="collapsed",
        help="PDF, DOCX, or TXT — max 50 MB",
    )

    if uploaded:
        fc1, fc2, fc3 = st.columns([3, 2, 1])
        with fc1:
            ext = uploaded.name.rsplit(".", 1)[-1].upper() if "." in uploaded.name else "FILE"
            icon = {"PDF": "📕", "DOCX": "📘", "TXT": "📄"}.get(ext, "📄")
            st.markdown(f"""
            <div style="display:flex; align-items:center; gap:10px; padding:8px 0;">
                <span style="font-size:22px">{icon}</span>
                <div>
                    <div style="color:#f1f5f9; font-weight:600; font-size:14px">{uploaded.name}</div>
                    <div style="color:#64748b; font-size:12px">{format_file_size(uploaded.size)}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with fc3:
            if st.button("Upload", type="primary", use_container_width=True):
                with st.spinner(f"Processing {uploaded.name}..."):
                    result = upload_document(ws["id"], uploaded.read(), uploaded.name)
                if result:
                    if result.get("is_processed"):
                        st.success(f"✅ **{result['filename']}** processed successfully!")
                    else:
                        st.warning(f"⚠️ Uploaded but processing failed: {result.get('processing_error', 'Unknown error')[:80]}")
                    st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    # Document list
    documents = get_documents(ws["id"])

    if not documents:
        st.markdown("""
        <div style="text-align:center; padding:60px; background:#1e2130;
                    border:1px dashed #2d3561; border-radius:14px;">
            <div style="font-size:40px">📭</div>
            <p style="color:#64748b; margin:12px 0 0 0;">
                No documents in this workspace yet. Upload one above.
            </p>
        </div>
        """, unsafe_allow_html=True)
        return

    # Stats row
    total = len(documents)
    processed = sum(1 for d in documents if d.get("is_processed"))
    total_size = sum(d.get("file_size_bytes") or 0 for d in documents)

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Documents", total)
    m2.metric("Processed", f"{processed} / {total}")
    m3.metric("Total Size", format_file_size(total_size))

    st.divider()
    st.markdown(f"""
    <p style="color:#94a3b8; font-size:11px; font-weight:600;
              letter-spacing:1.5px; text-transform:uppercase; margin-bottom:16px;">
        Documents in {ws['name']}
    </p>
    """, unsafe_allow_html=True)

    for doc in documents:
        ext  = (doc.get("file_type") or "").upper()
        icon = {"PDF": "📕", "DOCX": "📘", "TXT": "📄"}.get(ext, "📄")
        processed_flag = doc.get("is_processed", False)

        with st.container():
            st.markdown(f"""
            <div style="background:#1e2130; border:1px solid #2d3561; border-radius:12px;
                        padding:16px 20px; margin-bottom:12px;">
                <div style="display:flex; align-items:center; justify-content:space-between;">
                    <div style="display:flex; align-items:center; gap:12px;">
                        <span style="font-size:28px">{icon}</span>
                        <div>
                            <div style="font-weight:700; color:#f1f5f9; font-size:14px">
                                {doc['filename']}
                            </div>
                            <div style="color:#64748b; font-size:12px; margin-top:3px">
                                {ext} &nbsp;·&nbsp;
                                {format_file_size(doc.get('file_size_bytes'))} &nbsp;·&nbsp;
                                {doc.get('page_count') or '?'} pages &nbsp;·&nbsp;
                                {format_datetime(doc.get('created_at',''))}
                            </div>
                        </div>
                    </div>
                    <span class="badge {'badge-success' if processed_flag else 'badge-warning'}">
                        {'✓ Ready' if processed_flag else '⏳ Processing'}
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Action buttons
            a1, a2, a3, _ = st.columns([1, 1, 1, 3])
            with a1:
                if processed_flag:
                    if st.button("📋 Summary", key=f"sum_{doc['id']}", use_container_width=True):
                        with st.spinner("Generating summary..."):
                            res = get_document_summary(doc["id"], "executive")
                        if res:
                            st.session_state[f"summary_{doc['id']}"] = res["summary"]
                            st.rerun()
            with a2:
                if st.button("💬 Chat", key=f"chat_{doc['id']}", use_container_width=True):
                    st.session_state.page = "chat"
                    st.rerun()
            with a3:
                if st.button("🗑️ Delete", key=f"del_{doc['id']}", use_container_width=True):
                    if delete_document(doc["id"]):
                        st.success(f"Deleted **{doc['filename']}**")
                        st.rerun()

            # Summary panel
            if st.session_state.get(f"summary_{doc['id']}"):
                st.markdown(f"""
                <div style="background:rgba(99,102,241,0.08); border:1px solid rgba(99,102,241,0.2);
                            border-radius:10px; padding:16px 20px; margin-top:4px; margin-bottom:12px;">
                    <div style="font-weight:700; color:#818cf8; font-size:13px; margin-bottom:10px;">
                        📋 Executive Summary
                    </div>
                    <div style="color:#cbd5e1; font-size:13px; line-height:1.6;">
                        {st.session_state[f"summary_{doc['id']}"]}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button("Hide Summary", key=f"hide_{doc['id']}", type="secondary"):
                    del st.session_state[f"summary_{doc['id']}"]
                    st.rerun()
