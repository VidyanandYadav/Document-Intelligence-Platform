"""
Chat page — the main Q&A interface.

Provides a conversational interface for asking questions across
documents in a workspace, with cited answers and source display.
"""

import streamlit as st
from utils.api import (
    get_workspaces, get_conversations, query_documents,
    get_conversation, delete_conversation,
)
from utils.helpers import require_login, format_datetime, show_source_citation


def show():
    require_login()
    st.title("💬 Ask Questions")
    st.caption("Ask questions across your documents and get AI answers with source citations.")
    st.divider()

    # --- Workspace selector ---
    workspaces = get_workspaces()
    if not workspaces:
        st.info("You need at least one workspace with documents to start asking questions.")
        if st.button("Go to Workspaces"):
            st.session_state.page = "workspaces"
            st.rerun()
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    current_ws = st.session_state.get("current_workspace")
    default_idx = 0
    if current_ws and current_ws["name"] in ws_names:
        default_idx = list(ws_names.keys()).index(current_ws["name"])

    col1, col2 = st.columns([3, 1])
    with col1:
        selected_name = st.selectbox("Workspace", list(ws_names.keys()), index=default_idx)
        ws = ws_names[selected_name]
        st.session_state.current_workspace = ws
    with col2:
        top_k = st.number_input("Sources to retrieve", min_value=1, max_value=10, value=5)

    st.divider()

    # --- Conversation management ---
    conversations = get_conversations(ws["id"])

    left_col, right_col = st.columns([1, 3])

    with left_col:
        st.subheader("Conversations")
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            st.session_state.current_conversation = None
            st.rerun()

        st.divider()
        if conversations:
            for conv in conversations[:20]:
                title = conv.get("title") or "Untitled"
                is_active = (st.session_state.get("current_conversation") or {}).get("id") == conv["id"]
                label = f"{'▶ ' if is_active else ''}{title[:30]}{'...' if len(title) > 30 else ''}"
                col_a, col_b = st.columns([4, 1])
                with col_a:
                    if st.button(label, key=f"conv_{conv['id']}", use_container_width=True,
                                 type="primary" if is_active else "secondary"):
                        st.session_state.current_conversation = conv
                        st.rerun()
                with col_b:
                    if st.button("🗑", key=f"del_conv_{conv['id']}"):
                        delete_conversation(conv["id"])
                        if (st.session_state.get("current_conversation") or {}).get("id") == conv["id"]:
                            st.session_state.current_conversation = None
                        st.rerun()
        else:
            st.caption("No conversations yet.")

    with right_col:
        # --- Display message history ---
        current_conv = st.session_state.get("current_conversation")
        messages = []

        if current_conv:
            conv_data = get_conversation(current_conv["id"])
            if conv_data:
                messages = conv_data.get("messages", [])

        # Chat container
        chat_container = st.container(height=450)
        with chat_container:
            if messages:
                for msg in messages:
                    role = msg["role"]
                    with st.chat_message(role, avatar="🧑" if role == "user" else "🤖"):
                        st.markdown(msg["content"])
                        if role == "assistant" and msg.get("sources"):
                            with st.expander(f"📚 {len(msg['sources'])} source(s) cited", expanded=False):
                                for i, src in enumerate(msg["sources"]):
                                    show_source_citation(src, i)
            else:
                st.info("Ask a question below to start a conversation.")
                st.markdown("""
                **Example questions:**
                - *What is the main contribution of this paper?*
                - *What are the prohibited uses of AI tools?*
                - *How does the attention mechanism work?*
                - *What data security measures are required?*
                """)

        st.divider()

        # --- Question input ---
        with st.form("question_form", clear_on_submit=True):
            question = st.text_area(
                "Your question",
                placeholder="Ask anything about your documents...",
                height=80,
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Send ➤", type="primary", use_container_width=True)

        if submitted and question.strip():
            conv_id = current_conv["id"] if current_conv else None

            with st.spinner("Searching documents and generating answer..."):
                result = query_documents(
                    question=question.strip(),
                    workspace_id=ws["id"],
                    conversation_id=conv_id,
                    top_k=int(top_k),
                )

            if result:
                # Update or set current conversation
                new_conv = {"id": result["conversation_id"]}
                st.session_state.current_conversation = new_conv
                st.rerun()
