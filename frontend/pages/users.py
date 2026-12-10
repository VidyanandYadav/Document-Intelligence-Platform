"""User management page — admin only."""

import streamlit as st
import requests
from utils.api import BASE_URL, get_headers, handle_response
from utils.helpers import require_login, format_datetime


def show():
    require_login()
    user = st.session_state.get("user", {})
    if user.get("role") != "admin":
        st.error("Admin access required.")
        return

    st.title("👥 User Management")
    st.caption("Admin only: view and manage all user accounts.")
    st.divider()

    r = requests.get(f"{BASE_URL}/api/v1/users", headers=get_headers())
    users = handle_response(r)
    if not users:
        return

    st.subheader(f"{len(users)} registered user{'s' if len(users) != 1 else ''}")

    role_colors = {"admin": "🔴", "manager": "🟡", "viewer": "🟢"}
    for u in users:
        with st.container(border=True):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.markdown(f"**{u['full_name']}** — {u['email']}")
                st.caption(f"{role_colors.get(u['role'], '')} {u['role'].title()} · "
                           f"{'Active' if u['is_active'] else '⚠️ Inactive'} · "
                           f"Joined {format_datetime(u.get('created_at', ''))}")
            with col2:
                new_role = st.selectbox(
                    "Role", ["admin", "manager", "viewer"],
                    index=["admin", "manager", "viewer"].index(u["role"]),
                    key=f"role_{u['id']}"
                )
            with col3:
                if st.button("Update", key=f"upd_{u['id']}"):
                    r = requests.patch(
                        f"{BASE_URL}/api/v1/users/{u['id']}",
                        json={"role": new_role},
                        headers=get_headers()
                    )
                    if handle_response(r):
                        st.success("Updated.")
                        st.rerun()
