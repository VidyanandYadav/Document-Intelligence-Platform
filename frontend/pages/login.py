"""
Login and registration page.
Uses a hybrid approach:
  - Visual design via st.markdown HTML/CSS
  - Form logic via standard Streamlit widgets (which Streamlit themes properly)
"""

import streamlit as st
from utils.api import login, register, get_current_user


def show():
    # Inject full-page login CSS
    st.markdown("""
    <style>
    /* Full viewport background */
    .stApp { background: radial-gradient(ellipse at top left, #1e1b4b 0%, #0a0e1a 50%, #0f172a 100%) !important; }
    [data-testid="stSidebar"] { display: none !important; }
    section[data-testid="stSidebarContent"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    .block-container { padding: 0 !important; max-width: 100% !important; }

    /* Style the form inputs on this page */
    .stTextInput input {
        background: rgba(255,255,255,0.05) !important;
        border: 1.5px solid rgba(99,102,241,0.3) !important;
        border-radius: 10px !important;
        color: #e2e8f0 !important;
        padding: 12px 16px !important;
        font-size: 15px !important;
        transition: border-color 0.2s;
    }
    .stTextInput input:focus {
        border-color: #6366f1 !important;
        box-shadow: 0 0 0 3px rgba(99,102,241,0.15) !important;
    }
    .stTextInput label { color: #94a3b8 !important; font-size: 13px !important; font-weight: 500 !important; }

    /* Primary button */
    .stFormSubmitButton button, .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 12px 24px !important;
        font-size: 15px !important;
        font-weight: 600 !important;
        letter-spacing: 0.3px !important;
        transition: all 0.2s !important;
        box-shadow: 0 4px 20px rgba(99,102,241,0.4) !important;
    }
    .stFormSubmitButton button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 8px 30px rgba(99,102,241,0.5) !important;
    }
    .stButton > button[kind="secondary"] {
        background: transparent !important;
        border: 1.5px solid rgba(99,102,241,0.4) !important;
        color: #94a3b8 !important;
        border-radius: 10px !important;
        font-size: 14px !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # Layout: left hero | right form
    left, spacer, right = st.columns([1.1, 0.1, 1])

    # ── LEFT: Hero panel ──────────────────────────────────────────
    with left:
        st.markdown("""
        <div style="
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding: 60px 50px;
            background: linear-gradient(160deg, rgba(99,102,241,0.12) 0%, rgba(16,185,129,0.06) 100%);
            border-right: 1px solid rgba(99,102,241,0.15);
        ">
            <!-- Logo + name -->
            <div style="display:flex; align-items:center; gap:16px; margin-bottom:40px;">
                <div style="
                    width:56px; height:56px; border-radius:16px;
                    background:linear-gradient(135deg,#6366f1,#4f46e5);
                    display:flex; align-items:center; justify-content:center;
                    font-size:28px; box-shadow:0 8px 32px rgba(99,102,241,0.4);
                ">🧠</div>
                <div>
                    <div style="font-size:28px;font-weight:900;color:#f1f5f9;letter-spacing:-1px;">EKIS</div>
                    <div style="font-size:11px;color:#6366f1;font-weight:600;letter-spacing:3px;text-transform:uppercase;">Knowledge Intelligence</div>
                </div>
            </div>

            <!-- Headline -->
            <h1 style="
                font-size:38px; font-weight:900; color:#f1f5f9;
                line-height:1.2; margin:0 0 16px 0; letter-spacing:-1px;
            ">
                Your Documents.<br>
                <span style="background:linear-gradient(135deg,#6366f1,#10b981);
                             -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                             background-clip:text;">Your Intelligence.</span>
            </h1>
            <p style="font-size:16px;color:#64748b;line-height:1.7;margin:0 0 48px 0;max-width:360px;">
                Upload documents, ask questions in natural language,
                and receive AI-generated answers with exact page citations.
            </p>

            <!-- Feature list -->
            <div style="display:flex;flex-direction:column;gap:14px;">
        """, unsafe_allow_html=True)

        features = [
            ("#6366f1", "💬", "Multi-Document Q&A",    "Ask questions across all your documents simultaneously"),
            ("#10b981", "🎯", "Cited Answers",          "Every answer cites the exact document and page number"),
            ("#f59e0b", "📊", "Document Comparison",    "Compare findings and methodologies across papers"),
            ("#ef4444", "🔒", "Role-Based Security",    "Admin, Manager, and Viewer access levels"),
        ]
        for color, icon, title, desc in features:
            st.markdown(f"""
            <div style="
                display:flex; align-items:flex-start; gap:14px;
                padding:16px 18px;
                background:rgba(255,255,255,0.03);
                border:1px solid rgba(255,255,255,0.06);
                border-radius:12px;
                transition:all 0.2s;
            ">
                <div style="
                    width:38px; height:38px; border-radius:10px; flex-shrink:0;
                    background:{color}22; border:1px solid {color}44;
                    display:flex; align-items:center; justify-content:center; font-size:18px;
                ">{icon}</div>
                <div>
                    <div style="font-weight:700;color:#e2e8f0;font-size:14px;">{title}</div>
                    <div style="color:#475569;font-size:12px;margin-top:3px;line-height:1.5;">{desc}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("</div></div>", unsafe_allow_html=True)

    # ── RIGHT: Login form ─────────────────────────────────────────
    with right:
        st.markdown("""
        <div style="
            min-height:100vh; display:flex; flex-direction:column;
            justify-content:center; padding:60px 40px;
        ">
            <div style="
                background:rgba(17,24,39,0.8);
                border:1px solid rgba(99,102,241,0.2);
                border-radius:20px; padding:40px 36px;
                backdrop-filter:blur(20px);
                box-shadow:0 25px 60px rgba(0,0,0,0.5), 0 0 0 1px rgba(99,102,241,0.1);
            ">
                <div style="margin-bottom:28px;">
                    <h2 style="font-size:26px;font-weight:800;color:#f1f5f9;margin:0 0 6px 0;">
                        Welcome Back
                    </h2>
                    <p style="color:#475569;font-size:14px;margin:0;">
                        Sign in to access your knowledge base
                    </p>
                </div>
        """, unsafe_allow_html=True)

        with st.form("login_form", clear_on_submit=False):
            email    = st.text_input("Email Address", placeholder="you@company.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button("Sign In  →", use_container_width=True, type="primary")

        st.markdown("""
            <div style="text-align:center;margin-top:20px;">
                <span style="color:#475569;font-size:13px;">Don't have an account?</span>
            </div>
        """, unsafe_allow_html=True)

        if st.button("Create Account", use_container_width=True, type="secondary"):
            st.session_state.page = "register"
            st.rerun()

        st.markdown("</div></div>", unsafe_allow_html=True)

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


def show_register():
    st.markdown("""
    <style>
    .stApp { background: radial-gradient(ellipse at top left, #1e1b4b 0%, #0a0e1a 50%, #0f172a 100%) !important; }
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    .block-container { padding: 0 !important; max-width: 100% !important; }
    .stTextInput input {
        background: rgba(255,255,255,0.05) !important;
        border: 1.5px solid rgba(99,102,241,0.3) !important;
        border-radius: 10px !important; color: #e2e8f0 !important;
        padding: 12px 16px !important; font-size: 15px !important;
    }
    .stTextInput input:focus { border-color: #6366f1 !important; }
    .stTextInput label { color: #94a3b8 !important; font-size: 13px !important; font-weight: 500 !important; }
    .stFormSubmitButton button {
        background: linear-gradient(135deg,#6366f1,#4f46e5) !important;
        color: white !important; border: none !important; border-radius: 10px !important;
        font-size: 15px !important; font-weight: 600 !important;
        box-shadow: 0 4px 20px rgba(99,102,241,0.4) !important;
    }
    </style>
    """, unsafe_allow_html=True)

    left, spacer, right = st.columns([1.1, 0.1, 1])

    with left:
        st.markdown("""
        <div style="min-height:100vh;display:flex;flex-direction:column;
                    justify-content:center;padding:60px 50px;
                    background:linear-gradient(160deg,rgba(99,102,241,0.12) 0%,rgba(16,185,129,0.06) 100%);
                    border-right:1px solid rgba(99,102,241,0.15);">
            <div style="display:flex;align-items:center;gap:16px;margin-bottom:40px;">
                <div style="width:56px;height:56px;border-radius:16px;
                            background:linear-gradient(135deg,#6366f1,#4f46e5);
                            display:flex;align-items:center;justify-content:center;
                            font-size:28px;box-shadow:0 8px 32px rgba(99,102,241,0.4);">🧠</div>
                <div>
                    <div style="font-size:28px;font-weight:900;color:#f1f5f9;letter-spacing:-1px;">EKIS</div>
                    <div style="font-size:11px;color:#6366f1;font-weight:600;letter-spacing:3px;text-transform:uppercase;">Knowledge Intelligence</div>
                </div>
            </div>
            <h2 style="font-size:32px;font-weight:900;color:#f1f5f9;line-height:1.3;margin:0 0 16px 0;">
                Start Your Journey
            </h2>
            <p style="font-size:15px;color:#64748b;line-height:1.7;max-width:360px;">
                Join EKIS and transform how your team interacts with documents.
                Upload, query, and discover insights from any document instantly.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with right:
        st.markdown("""
        <div style="min-height:100vh;display:flex;flex-direction:column;
                    justify-content:center;padding:60px 40px;">
            <div style="background:rgba(17,24,39,0.8);border:1px solid rgba(99,102,241,0.2);
                        border-radius:20px;padding:40px 36px;
                        box-shadow:0 25px 60px rgba(0,0,0,0.5);">
                <h2 style="font-size:26px;font-weight:800;color:#f1f5f9;margin:0 0 6px 0;">
                    Create Account
                </h2>
                <p style="color:#475569;font-size:14px;margin:0 0 28px 0;">
                    Fill in your details to get started
                </p>
        """, unsafe_allow_html=True)

        with st.form("register_form", clear_on_submit=False):
            full_name = st.text_input("Full Name", placeholder="John Smith")
            email     = st.text_input("Email Address", placeholder="you@company.com")
            password  = st.text_input("Password", type="password", placeholder="Min. 8 characters")
            confirm   = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
            submitted = st.form_submit_button("Create Account  →", use_container_width=True, type="primary")

        st.markdown("</div></div>", unsafe_allow_html=True)

        if submitted:
            if not all([full_name, email, password, confirm]):
                st.error("All fields are required.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif len(password) < 8:
                st.error("Password must be at least 8 characters.")
            else:
                with st.spinner("Creating your account..."):
                    result = register(email, full_name, password)
                if result:
                    st.success("✅ Account created! Signing you in...")
                    st.session_state.page = "login"
                    st.rerun()

        if st.button("← Back to Sign In", use_container_width=True, type="secondary"):
            st.session_state.page = "login"
            st.rerun()
