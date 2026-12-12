"""User management page — admin only, professional redesign."""

import streamlit as st
import requests
from utils.api import BASE_URL, get_headers, handle_response
from utils.helpers import require_login, format_datetime


def show():
    require_login()
    user = st.session_state.get("user", {})
    if user.get("role") != "admin":
        st.markdown("""
        <div style="text-align:center; padding:60px; background:#1e2130;
                    border:1px solid rgba(239,68,68,0.3); border-radius:14px;">
            <div style="font-size:40px">🔐</div>
            <h3 style="color:#ef4444; margin:12px 0 6px 0;">Access Denied</h3>
            <p style="color:#64748b; margin:0;">Administrator access is required to view this page.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <h1 style="font-size:28px; font-weight:800; margin:0;">👥 User Management</h1>
        <p style="color:#64748b; margin:4px 0 0 0; font-size:14px;">
            View and manage all registered user accounts.
        </p>
    </div>
    """, unsafe_allow_html=True)

    r = requests.get(f"{BASE_URL}/api/v1/users", headers=get_headers())
    users = handle_response(r)
    if not users:
        return

    # Stats
    total   = len(users)
    active  = sum(1 for u in users if u.get("is_active"))
    admins  = sum(1 for u in users if u.get("role") == "admin")

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Users", total)
    m2.metric("Active", active)
    m3.metric("Admins", admins)

    st.divider()
    st.markdown(f"""
    <p style="color:#94a3b8; font-size:11px; font-weight:600;
              letter-spacing:1.5px; text-transform:uppercase; margin-bottom:16px;">
        {total} User{'s' if total != 1 else ''}
    </p>
    """, unsafe_allow_html=True)

    role_colors = {
        "admin":   ("🔴", "#ef4444", "rgba(239,68,68,0.15)"),
        "manager": ("🟡", "#f59e0b", "rgba(245,158,11,0.15)"),
        "viewer":  ("🟢", "#10b981", "rgba(16,185,129,0.15)"),
    }

    for u in users:
        icon, color, bg = role_colors.get(u.get("role", "viewer"), ("⚪", "#94a3b8", "rgba(148,163,184,0.1)"))
        active_badge = (
            '<span class="badge badge-success">Active</span>'
            if u.get("is_active")
            else '<span class="badge badge-danger">Inactive</span>'
        )

        st.markdown(f"""
        <div style="background:#1e2130; border:1px solid #2d3561; border-radius:12px;
                    padding:16px 20px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; justify-content:space-between;
                        flex-wrap:wrap; gap:12px;">
                <div style="display:flex; align-items:center; gap:14px;">
                    <div style="width:42px; height:42px; border-radius:50%;
                                background:{bg}; border:2px solid {color};
                                display:flex; align-items:center; justify-content:center;
                                font-size:18px; font-weight:800; color:{color};">
                        {u['full_name'][0].upper()}
                    </div>
                    <div>
                        <div style="font-weight:700; color:#f1f5f9; font-size:14px">
                            {u['full_name']}
                        </div>
                        <div style="color:#64748b; font-size:12px; margin-top:2px">
                            {u['email']} &nbsp;·&nbsp; Joined {format_datetime(u.get('created_at',''))}
                        </div>
                    </div>
                </div>
                <div style="display:flex; align-items:center; gap:10px;">
                    {active_badge}
                    <span style="background:{bg}; color:{color}; border:1px solid {color};
                                 padding:3px 10px; border-radius:20px;
                                 font-size:11px; font-weight:700; text-transform:uppercase;
                                 letter-spacing:0.5px;">
                        {icon} {u['role'].title()}
                    </span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Role update controls
        with st.expander(f"⚙️  Manage {u['full_name']}", expanded=False):
            ec1, ec2, ec3 = st.columns([2, 2, 1])
            with ec1:
                new_role = st.selectbox(
                    "Role",
                    ["admin", "manager", "viewer"],
                    index=["admin", "manager", "viewer"].index(u.get("role", "viewer")),
                    key=f"role_{u['id']}",
                )
            with ec2:
                new_active = st.selectbox(
                    "Status",
                    ["Active", "Inactive"],
                    index=0 if u.get("is_active") else 1,
                    key=f"status_{u['id']}",
                )
            with ec3:
                st.markdown("<div style='margin-top:26px'>", unsafe_allow_html=True)
                if st.button("Update", key=f"upd_{u['id']}", type="primary", use_container_width=True):
                    payload = {
                        "role": new_role,
                        "is_active": new_active == "Active",
                    }
                    resp = requests.patch(
                        f"{BASE_URL}/api/v1/users/{u['id']}",
                        json=payload,
                        headers=get_headers()
                    )
                    if handle_response(resp):
                        st.success("✅ Updated successfully.")
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
