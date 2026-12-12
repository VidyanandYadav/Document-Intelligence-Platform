"""Chat page — professional Q&A interface."""

import streamlit as st
from utils.api import (
    get_workspaces, get_conversations, query_documents,
    get_conversation, delete_conversation,
)
from utils.helpers import require_login, format_datetime, show_source_citation


def show():
    require_login()

    # Page header
    st.markdown("""
    <div style="margin-bottom: 24px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">💬 Ask Questions</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            Ask anything across your documents — get AI answers with exact source citations.
        </p>
    </div>
    """, unsafe_allow_html=True)

    workspaces = get_workspaces()
    if not workspaces:
        st.markdown("""
        <div style="text-align:center; padding:60px 20px; background:#1e2130;
                    border:1px solid #2d3561; border-radius:16px; margin-top:40px;">
            <div style="font-size:48px; margin-bottom:16px;">📂</div>
            <h3 style="color:#f1f5f9; margin:0 0 8px 0;">No Workspaces Found</h3>
            <p style="color:#64748b; margin:0;">Create a workspace and upload documents to get started.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("➕  Create Workspace", type="primary"):
            st.session_state.page = "workspaces"
            st.rerun()
        return

    # Controls row
    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_idx = 0
    if current_ws and current_ws.get("name") in ws_names:
        default_idx = list(ws_names.keys()).index(current_ws["name"])

    ctrl1, ctrl2 = st.columns([4, 1])
    with ctrl1:
        selected_name = st.selectbox("Workspace", list(ws_names.keys()),
                                     index=default_idx, label_visibility="collapsed")
        ws = ws_names[selected_name]
        st.session_state.current_workspace = ws
    with ctrl2:
        top_k = st.number_input("Sources", min_value=1, max_value=10, value=5,
                                label_visibility="collapsed", help="Number of sources to retrieve")

    st.divider()

    # Two-column layout: conversations list | chat area
    conv_col, chat_col = st.columns([1, 3], gap="medium")

    with conv_col:
        st.markdown("""
        <p style="color:#94a3b8;font-size:11px;font-weight:600;
                  letter-spacing:1.5px;text-transform:uppercase;margin-bottom:12px">
            Conversations
        </p>
        """, unsafe_allow_html=True)

        if st.button("➕  New Chat", use_container_width=True, type="primary"):
            st.session_state.current_conversation = None
            st.rerun()

        st.markdown("<div style='margin-top:12px'>", unsafe_allow_html=True)
        conversations = get_conversations(ws["id"])

        if conversations:
            for conv in conversations[:20]:
                title = (conv.get("title") or "Untitled Chat")[:28]
                is_active = (
                    st.session_state.get("current_conversation") or {}
                ).get("id") == conv["id"]

                prefix = "▶ " if is_active else ""
                c1, c2 = st.columns([5, 1])
                with c1:
                    if st.button(
                        f"{prefix}{title}",
                        key=f"conv_{conv['id']}",
                        use_container_width=True,
                        type="primary" if is_active else "secondary",
                    ):
                        st.session_state.current_conversation = conv
                        st.rerun()
                with c2:
                    if st.button("✕", key=f"del_conv_{conv['id']}",
                                 help="Delete conversation"):
                        delete_conversation(conv["id"])
                        if (st.session_state.get("current_conversation") or {}).get("id") == conv["id"]:
                            st.session_state.current_conversation = None
                        st.rerun()
        else:
            st.markdown("""
            <p style="color:#475569; font-size:12px; text-align:center; margin-top:16px;">
                No conversations yet.<br>Start by asking a question.
            </p>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with chat_col:
        current_conv = st.session_state.get("current_conversation")
        messages = []

        if current_conv:
            conv_data = get_conversation(current_conv["id"])
            if conv_data:
                messages = conv_data.get("messages", [])

        # Messages area
        chat_area = st.container(height=460)
        with chat_area:
            if messages:
                for msg in messages:
                    role = msg["role"]
                    avatar = "🧑" if role == "user" else "🤖"
                    with st.chat_message(role, avatar=avatar):
                        st.markdown(msg["content"])
                        if role == "assistant" and msg.get("sources"):
                            with st.expander(
                                f"📚  {len(msg['sources'])} source{'s' if len(msg['sources']) != 1 else ''} cited",
                                expanded=False
                            ):
                                for i, src in enumerate(msg["sources"]):
                                    show_source_citation(src, i)
            else:
                # Empty state
                st.markdown("""
                <div style="text-align:center; padding:40px 20px; color:#475569;">
                    <div style="font-size:40px; margin-bottom:12px;">💡</div>
                    <p style="font-size:14px; font-weight:600; color:#64748b; margin:0 0 20px 0;">
                        Try asking something like:
                    </p>
                </div>
                """, unsafe_allow_html=True)
                examples = [
                    "What is the main contribution of this research?",
                    "What are the prohibited uses of AI tools?",
                    "Summarise the key findings across all documents.",
                    "How does the attention mechanism work?",
                ]
                for ex in examples:
                    st.markdown(f"""
                    <div style="background:rgba(99,102,241,0.08); border:1px solid rgba(99,102,241,0.2);
                                border-radius:8px; padding:10px 14px; margin:6px 0;
                                color:#94a3b8; font-size:13px; font-style:italic;">
                        "{ex}"
                    </div>
                    """, unsafe_allow_html=True)

        # Input area
        st.divider()
        with st.form("question_form", clear_on_submit=True):
            q_col, btn_col = st.columns([6, 1])
            with q_col:
                question = st.text_area(
                    "Question",
                    placeholder="Ask a question about your documents...",
                    height=72,
                    label_visibility="collapsed",
                )
            with btn_col:
                st.markdown("<div style='margin-top:14px'>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Send ➤", type="primary",
                                                  use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)

        if submitted and question.strip():
            conv_id = (current_conv or {}).get("id")
            with st.spinner("Searching documents and generating answer..."):
                result = query_documents(
                    question=question.strip(),
                    workspace_id=ws["id"],
                    conversation_id=conv_id,
                    top_k=int(top_k),
                )
            if result:
                st.session_state.current_conversation = {"id": result["conversation_id"]}
                st.rerun()
