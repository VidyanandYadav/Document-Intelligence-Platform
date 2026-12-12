"""Conversation history page — professional redesign."""

import streamlit as st
from utils.api import get_workspaces, get_conversations, get_conversation, delete_conversation
from utils.helpers import require_login, format_datetime, show_source_citation


def show():
    require_login()

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">🕓 Conversation History</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            Browse your past Q&A sessions with full message threads and source citations.
        </p>
    </div>
    """, unsafe_allow_html=True)

    workspaces = get_workspaces()
    if not workspaces:
        st.info("No workspaces found.")
        return

    ws_names = {ws["name"]: ws for ws in workspaces}
    selected_name = st.selectbox(
        "Filter by Workspace",
        ["All Workspaces"] + list(ws_names.keys())
    )

    all_conversations = []
    if selected_name == "All Workspaces":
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

    st.divider()

    if not all_conversations:
        st.markdown("""
        <div style="text-align:center; padding:60px; background:#1e2130;
                    border:1px dashed #2d3561; border-radius:14px;">
            <div style="font-size:40px">💬</div>
            <p style="color:#64748b; margin:12px 0 0 0;">
                No conversations yet. Go to <strong style="color:#f1f5f9">Ask Questions</strong> to start one.
            </p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"""
    <p style="color:#94a3b8; font-size:11px; font-weight:600;
              letter-spacing:1.5px; text-transform:uppercase; margin-bottom:16px;">
        {len(all_conversations)} Conversation{'s' if len(all_conversations) != 1 else ''}
    </p>
    """, unsafe_allow_html=True)

    for conv in all_conversations:
        title = conv.get("title") or "Untitled Conversation"
        ws_name = conv.get("workspace_name", "")
        updated = format_datetime(conv.get("updated_at", ""))

        with st.expander(f"💬  {title[:60]}{'...' if len(title) > 60 else ''}  —  {ws_name}  ·  {updated}"):
            # Delete button
            del_col, _ = st.columns([1, 5])
            with del_col:
                if st.button("🗑️ Delete", key=f"del_{conv['id']}", type="secondary"):
                    delete_conversation(conv["id"])
                    st.rerun()

            st.divider()

            conv_data = get_conversation(conv["id"])
            if conv_data and conv_data.get("messages"):
                for msg in conv_data["messages"]:
                    role = msg["role"]
                    avatar = "🧑" if role == "user" else "🤖"
                    with st.chat_message(role, avatar=avatar):
                        st.markdown(msg["content"])
                        if role == "assistant" and msg.get("sources"):
                            with st.expander(
                                f"📚  {len(msg['sources'])} source{'s' if len(msg['sources']) != 1 else ''} cited",
                                expanded=False
                            ):
                                for i, src in enumerate(msg["sources"][:3]):
                                    show_source_citation(src, i)
            else:
                st.markdown(
                    "<p style='color:#475569; font-size:13px'>No messages in this conversation.</p>",
                    unsafe_allow_html=True
                )
