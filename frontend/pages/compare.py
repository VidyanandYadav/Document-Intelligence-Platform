"""Document comparison page — professional redesign."""

import streamlit as st
from utils.api import get_workspaces, get_documents, compare_documents
from utils.helpers import require_login


def show():
    require_login()

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">📊 Compare Documents</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            Select two or more documents and let Gemini compare their findings, methodology, and conclusions.
        </p>
    </div>
    """, unsafe_allow_html=True)

    workspaces = get_workspaces()
    if not workspaces:
        st.info("Create a workspace and upload documents first.")
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_idx = 0
    if current_ws and current_ws.get("name") in ws_names:
        default_idx = list(ws_names.keys()).index(current_ws["name"])

    selected_name = st.selectbox("Workspace", list(ws_names.keys()), index=default_idx)
    ws = ws_names[selected_name]

    documents = get_documents(ws["id"])
    processed_docs = [d for d in documents if d.get("is_processed")]

    if len(processed_docs) < 2:
        st.markdown("""
        <div style="text-align:center; padding:60px; background:#1e2130;
                    border:1px dashed #2d3561; border-radius:14px; margin-top:20px;">
            <div style="font-size:40px">📂</div>
            <p style="color:#64748b; margin:12px 0 0 0;">
                You need at least <strong style="color:#f1f5f9">2 processed documents</strong>
                in this workspace to compare.
            </p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.divider()

    # Selection panel
    st.markdown("""
    <div style="background:#1e2130; border:1px solid #2d3561; border-radius:14px;
                padding:24px 28px; margin-bottom:24px;">
        <h3 style="color:#f1f5f9; font-size:16px; margin:0 0 16px 0; font-weight:700;">
            🗂️ Select Documents to Compare
        </h3>
    """, unsafe_allow_html=True)

    doc_names = {d["filename"]: d for d in processed_docs}
    selected_names = st.multiselect(
        "Choose documents (minimum 2)",
        list(doc_names.keys()),
        help="Select 2 or more processed documents"
    )
    question = st.text_area(
        "Comparison Question",
        value="Compare the main topics, findings, and conclusions of these documents.",
        height=80,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        compare_btn = st.button(
            "⚡ Run Comparison",
            type="primary",
            use_container_width=True,
            disabled=len(selected_names) < 2,
        )

    if compare_btn and len(selected_names) >= 2:
        doc_ids = [doc_names[n]["id"] for n in selected_names]
        with st.spinner(f"Comparing {len(selected_names)} documents with Gemini..."):
            result = compare_documents(ws["id"], doc_ids, question)

        if result:
            st.divider()
            # Header
            st.markdown(f"""
            <div style="background:rgba(99,102,241,0.08); border:1px solid rgba(99,102,241,0.2);
                        border-radius:12px; padding:16px 20px; margin-bottom:20px;
                        display:flex; align-items:center; gap:12px;">
                <span style="font-size:24px">📊</span>
                <div>
                    <div style="font-weight:700; color:#f1f5f9; font-size:15px">
                        Comparison Results
                    </div>
                    <div style="color:#64748b; font-size:12px; margin-top:3px">
                        {' vs '.join(result.get('documents_compared', []))}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            main_col, side_col = st.columns([3, 1])
            with main_col:
                st.markdown(result["comparison"])
            with side_col:
                st.markdown("""
                <div style="background:#1e2130; border:1px solid #2d3561;
                            border-radius:12px; padding:16px;">
                    <div style="color:#94a3b8; font-size:11px; font-weight:600;
                                letter-spacing:1.5px; text-transform:uppercase;
                                margin-bottom:12px;">Documents Compared</div>
                """, unsafe_allow_html=True)
                for doc_name in result.get("documents_compared", []):
                    ext = doc_name.rsplit(".", 1)[-1].upper() if "." in doc_name else ""
                    icon = {"PDF": "📕", "DOCX": "📘", "TXT": "📄"}.get(ext, "📄")
                    st.markdown(f"""
                    <div style="display:flex; align-items:center; gap:8px;
                                margin-bottom:8px; padding:8px 10px;
                                background:rgba(255,255,255,0.03); border-radius:8px;">
                        <span>{icon}</span>
                        <span style="color:#cbd5e1; font-size:12px;
                                     word-break:break-word;">{doc_name}</span>
                    </div>
                    """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
