"""Document management page — upload, list, summarise, delete."""

import streamlit as st
from utils.api import (
    get_workspaces, get_documents, upload_document,
    delete_document, get_document_summary,
)
from utils.helpers import require_login, format_file_size, format_datetime, show_processing_status


def show():
    require_login()
    st.title("📄 Documents")
    st.divider()

    # --- Workspace selector ---
    workspaces = get_workspaces()
    if not workspaces:
        st.info("Create a workspace first before uploading documents.")
        if st.button("Go to Workspaces"):
            st.session_state.page = "workspaces"
            st.rerun()
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_name = current_ws["name"] if current_ws and current_ws["name"] in ws_names else list(ws_names.keys())[0]

    selected_name = st.selectbox("Select Workspace", list(ws_names.keys()), index=list(ws_names.keys()).index(default_name))
    ws = ws_names[selected_name]
    st.session_state.current_workspace = ws

    st.divider()

    # --- Upload section ---
    with st.expander("📤 Upload Document", expanded=True):
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["pdf", "docx", "txt"],
            help="PDF, DOCX, or TXT files up to 50 MB"
        )
        if uploaded_file:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.info(f"**{uploaded_file.name}** — {format_file_size(uploaded_file.size)}")
            with col2:
                if st.button("Upload & Process", type="primary", use_container_width=True):
                    with st.spinner(f"Uploading and processing {uploaded_file.name}..."):
                        result = upload_document(ws["id"], uploaded_file.read(), uploaded_file.name)
                    if result:
                        if result.get("is_processed"):
                            st.success(f"✅ **{result['filename']}** uploaded and processed successfully!")
                        else:
                            st.warning(f"⚠️ Uploaded but processing failed: {result.get('processing_error', 'Unknown error')}")
                        st.rerun()

    st.divider()

    # --- Document list ---
    documents = get_documents(ws["id"])

    if not documents:
        st.info(f"No documents in **{ws['name']}** yet. Upload one above.")
        return

    st.subheader(f"{len(documents)} Document{'s' if len(documents) != 1 else ''} in **{ws['name']}**")

    for doc in documents:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns([4, 1, 1, 1])
            with col1:
                icon = {"pdf": "📕", "docx": "📘", "txt": "📄"}.get(doc.get("file_type", ""), "📄")
                st.markdown(f"**{icon} {doc['filename']}**")
                meta_parts = []
                if doc.get("file_type"):
                    meta_parts.append(doc["file_type"].upper())
                if doc.get("file_size_bytes"):
                    meta_parts.append(format_file_size(doc["file_size_bytes"]))
                if doc.get("page_count"):
                    meta_parts.append(f"{doc['page_count']} page{'s' if doc['page_count'] != 1 else ''}")
                meta_parts.append(format_datetime(doc.get("created_at", "")))
                st.caption(" · ".join(meta_parts))

            with col2:
                processed = doc.get("is_processed", False)
                if processed:
                    st.success("✅ Ready")
                else:
                    st.warning("⏳ Pending")

            with col3:
                if doc.get("is_processed"):
                    if st.button("📋 Summary", key=f"sum_{doc['id']}", use_container_width=True):
                        with st.spinner("Generating summary..."):
                            result = get_document_summary(doc["id"], "executive")
                        if result:
                            st.session_state[f"summary_{doc['id']}"] = result["summary"]
                            st.rerun()

            with col4:
                if st.button("🗑️ Delete", key=f"del_{doc['id']}", use_container_width=True):
                    if delete_document(doc["id"]):
                        st.success(f"Deleted **{doc['filename']}**")
                        st.rerun()

            # Show summary if generated
            if st.session_state.get(f"summary_{doc['id']}"):
                st.info("**📋 Executive Summary:**")
                st.markdown(st.session_state[f"summary_{doc['id']}"])
                if st.button("Hide Summary", key=f"hide_{doc['id']}"):
                    del st.session_state[f"summary_{doc['id']}"]
                    st.rerun()
