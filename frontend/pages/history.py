"""Conversation history page."""

import streamlit as st
from utils.api import get_workspaces, get_conversations, get_conversation, delete_conversation
from utils.helpers import require_login, format_datetime, show_source_citation


def show():
    require_login()
    st.title("🕓 Conversation History")
    st.divider()

    workspaces = get_workspaces()
    if not workspaces:
        st.info("No workspaces found.")
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    selected_name = st.selectbox("Filter by workspace", ["All workspaces"] + list(ws_names.keys()))

    all_conversations = []
    if selected_name == "All workspaces":
        for ws in workspaces:
            convs = get_conversations(ws["id"])
            for c in convs:
                c["workspace_name"] = ws["name"]
            all_conversations.extend(convs)
    else:
        ws = ws_names[selected_name]
        all_conversations = get_conversations(ws["id"])
        for c in all_conversations:
            c["workspace_name"] = selected_name

    if not all_conversations:
        st.info("No conversations found.")
        return

    st.subheader(f"{len(all_conversations)} conversation{'s' if len(all_conversations) != 1 else ''}")

    for conv in all_conversations:
        with st.expander(
            f"💬 {conv.get('title') or 'Untitled'} — {conv.get('workspace_name', '')} — "
            f"{format_datetime(conv.get('updated_at', ''))}"
        ):
            col1, col2 = st.columns([5, 1])
            with col2:
                if st.button("🗑️ Delete", key=f"del_{conv['id']}"):
                    delete_conversation(conv["id"])
                    st.rerun()

            conv_data = get_conversation(conv["id"])
            if conv_data and conv_data.get("messages"):
                for msg in conv_data["messages"]:
                    role = msg["role"]
                    avatar = "🧑" if role == "user" else "🤖"
                    with st.chat_message(role, avatar=avatar):
                        st.markdown(msg["content"])
                        if role == "assistant" and msg.get("sources"):
                            st.caption(f"📚 {len(msg['sources'])} source(s) cited")
                            for i, src in enumerate(msg["sources"][:3]):
                                show_source_citation(src, i)
            else:
                st.caption("No messages in this conversation.")
