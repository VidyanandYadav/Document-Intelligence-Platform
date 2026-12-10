"""Document comparison page."""

import streamlit as st
from utils.api import get_workspaces, get_documents, compare_documents
from utils.helpers import require_login


def show():
    require_login()
    st.title("📊 Compare Documents")
    st.caption("Select two or more documents and ask Gemini to compare their findings, methodology, or conclusions.")
    st.divider()

    workspaces = get_workspaces()
    if not workspaces:
        st.info("Create a workspace and upload documents first.")
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_idx = 0
    if current_ws and current_ws["name"] in ws_names:
        default_idx = list(ws_names.keys()).index(current_ws["name"])

    selected_name = st.selectbox("Workspace", list(ws_names.keys()), index=default_idx)
    ws = ws_names[selected_name]

    documents = get_documents(ws["id"])
    processed_docs = [d for d in documents if d.get("is_processed")]

    if len(processed_docs) < 2:
        st.warning("You need at least 2 processed documents in this workspace to compare.")
        return

    st.subheader("Select Documents to Compare")
    doc_names = {d["filename"]: d for d in processed_docs}
    selected_names = st.multiselect(
        "Choose documents (minimum 2)",
        list(doc_names.keys()),
        help="Select 2 or more documents"
    )

    st.divider()
    st.subheader("Comparison Question")
    question = st.text_area(
        "What do you want to compare?",
        value="Compare the main topics, findings, and conclusions of these documents.",
        height=80,
    )

    if st.button("Compare", type="primary", disabled=len(selected_names) < 2):
        doc_ids = [doc_names[n]["id"] for n in selected_names]
        with st.spinner(f"Comparing {len(selected_names)} documents with Gemini..."):
            result = compare_documents(ws["id"], doc_ids, question)

        if result:
            st.success("Comparison complete!")
            st.divider()
            st.subheader("Comparison Results")
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(result["comparison"])
            with col2:
                st.info("**Documents compared:**")
                for doc_name in result.get("documents_compared", []):
                    st.markdown(f"• {doc_name}")
