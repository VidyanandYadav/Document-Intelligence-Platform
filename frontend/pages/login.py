"""Login and registration page — professional redesign."""

import streamlit as st
from utils.api import login, register, get_current_user


def show():
    # Two-column layout: left = branding, right = form
    left, right = st.columns([1.2, 1], gap="large")

    with left:
        st.markdown("<div style='padding: 60px 40px'>", unsafe_allow_html=True)
        st.markdown("""
        <div style="margin-bottom: 40px;">
            <div style="font-size: 48px; margin-bottom: 12px;">🧠</div>
            <h1 style="font-size: 36px; font-weight: 900; margin: 0;
                       background: linear-gradient(135deg, #6366f1, #10b981);
                       -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                       background-clip: text;">
                EKIS
            </h1>
            <p style="font-size: 18px; color: #94a3b8; margin: 8px 0 32px 0; font-weight: 500;">
                Enterprise Knowledge Intelligence System
            </p>
        </div>
        """, unsafe_allow_html=True)

        features = [
            ("💬", "Multi-Document Q&A",     "Ask questions across all your documents at once"),
            ("🎯", "Cited Answers",           "Every answer references the exact source page"),
            ("📊", "Document Comparison",     "Compare findings across research papers"),
            ("🔒", "Role-Based Access",       "Admin, Manager, and Viewer permission levels"),
        ]
        for icon, title, desc in features:
            st.markdown(f"""
            <div style="display:flex; align-items:flex-start; gap:14px;
                        margin-bottom:20px; padding:14px 16px;
                        background:rgba(99,102,241,0.06);
                        border:1px solid rgba(99,102,241,0.15);
                        border-radius:10px;">
                <span style="font-size:22px; margin-top:2px">{icon}</span>
                <div>
                    <div style="font-weight:700; color:#f1f5f9; font-size:14px">{title}</div>
                    <div style="color:#64748b; font-size:12px; margin-top:3px">{desc}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div style='padding: 60px 20px'>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background: #1e2130; border: 1px solid #2d3561;
                    border-radius: 16px; padding: 36px 32px; margin-bottom: 24px;">
            <h2 style="font-size: 24px; font-weight: 800; color: #f1f5f9;
                       margin: 0 0 6px 0;">Welcome Back</h2>
            <p style="color: #64748b; font-size: 14px; margin: 0 0 28px 0;">
                Sign in to your EKIS account
            </p>
        """, unsafe_allow_html=True)

        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("Email Address", placeholder="you@company.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button(
                "Sign In →", use_container_width=True, type="primary"
            )

        st.markdown("</div>", unsafe_allow_html=True)

        if submitted:
            if not email or not password:
                st.error("Please enter both email and password.")
            else:
                with st.spinner("Signing in..."):
                    result = login(email, password)
                if result:
                    st.session_state.token = result["access_token"]
                    user = get_current_user()
                    if user:
                        st.session_state.user = user
                        st.session_state.page = "chat"
                        st.rerun()

        st.markdown("""
        <div style="text-align:center; color:#64748b; font-size:13px; margin-top:8px;">
            Don't have an account?
        </div>
        """, unsafe_allow_html=True)
        if st.button("Create Account", use_container_width=True, type="secondary"):
            st.session_state.page = "register"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


def show_register():
    left, right = st.columns([1.2, 1], gap="large")

    with left:
        st.markdown("<div style='padding: 60px 40px'>", unsafe_allow_html=True)
        st.markdown("""
        <div>
            <div style="font-size: 48px; margin-bottom: 12px;">🧠</div>
            <h1 style="font-size: 36px; font-weight: 900; margin: 0;
                       background: linear-gradient(135deg, #6366f1, #10b981);
                       -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                       background-clip: text;">EKIS</h1>
            <p style="font-size: 16px; color: #94a3b8; margin: 10px 0 0 0;">
                Create your account and start building your knowledge base.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div style='padding: 60px 20px'>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background: #1e2130; border: 1px solid #2d3561;
                    border-radius: 16px; padding: 36px 32px;">
            <h2 style="font-size: 24px; font-weight: 800; color: #f1f5f9;
                       margin: 0 0 6px 0;">Create Account</h2>
            <p style="color: #64748b; font-size: 14px; margin: 0 0 28px 0;">
                Join EKIS to manage your documents intelligently
            </p>
        """, unsafe_allow_html=True)

        with st.form("register_form", clear_on_submit=False):
            full_name = st.text_input("Full Name", placeholder="John Smith")
            email     = st.text_input("Email Address", placeholder="you@company.com")
            password  = st.text_input("Password", type="password",
                                      placeholder="Min. 8 characters")
            confirm   = st.text_input("Confirm Password", type="password",
                                      placeholder="Re-enter password")
            submitted = st.form_submit_button(
                "Create Account →", use_container_width=True, type="primary"
            )

        st.markdown("</div></div>", unsafe_allow_html=True)

        if submitted:
            if not all([full_name, email, password, confirm]):
                st.error("All fields are required.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif len(password) < 8:
                st.error("Password must be at least 8 characters.")
            else:
                with st.spinner("Creating account..."):
                    result = register(email, full_name, password)
                if result:
                    st.success("✅ Account created successfully! Please sign in.")
                    st.session_state.page = "login"
                    st.rerun()

        if st.button("← Back to Sign In", use_container_width=True, type="secondary"):
            st.session_state.page = "login"
            st.rerun()
