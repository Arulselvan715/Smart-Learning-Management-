import streamlit as st

from database.connection import test_connection
from modules.learner import (
    authenticate_learner,
    get_learner_profile,
    is_valid_email,
    register_learner,
)


def init_session_state():
    """Initialize shared Streamlit session state keys once per session."""
    if "learner" not in st.session_state:
        st.session_state.learner = None
    if "missing_skills" not in st.session_state:
        st.session_state.missing_skills = []
    if "last_skill_gap" not in st.session_state:
        st.session_state.last_skill_gap = None


def logout_learner():
    """Clear learner session state on logout."""
    st.session_state.learner = None
    st.session_state.missing_skills = []
    st.session_state.last_skill_gap = None


def render_db_status_banner():
    """Show an actionable warning if MySQL is unreachable."""
    ok, message = test_connection()
    if not ok:
        st.error(
            f"⚠️ **Database Connection Unavailable**\n\n{message}\n\n"
            "Make sure MySQL is running and your `.env` credentials are configured "
            "(or start the stack with `docker compose up --build`)."
        )
    return ok


def render_sidebar():
    """Render shared sidebar with active learner info and Logout button."""
    init_session_state()

    with st.sidebar:
        st.markdown("### 🎓 Smart Learning")
        st.caption("Skill Gap & Recommendation Platform")
        st.divider()

        learner = st.session_state.get("learner")
        if learner:
            profile = get_learner_profile(learner["learner_id"])
            display_name = profile["full_name"] if profile else learner["full_name"]
            display_role = (
                profile["role_name"]
                if profile and profile.get("role_name")
                else "Not selected yet"
            )
            st.markdown(f"**👤 {display_name}**")
            st.caption(learner["email"])
            st.caption(f"🎯 Target Role: **{display_role}**")

            if st.button("🚪 Logout", key="sidebar_logout_btn", width="stretch"):
                logout_learner()
                st.rerun()
        else:
            st.info("Not signed in. Register or log in to access all modules.")

        st.divider()
        st.caption("Workflow: Profile → Skills → Gap → Courses → Progress")


def render_auth_forms(key_prefix="auth"):
    """Render reusable Registration and Login tabs."""
    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Register"])

    with login_tab:
        st.subheader("Learner Login")
        with st.form(f"{key_prefix}_login_form"):
            email = st.text_input("Email Address", key=f"{key_prefix}_login_email")
            password = st.text_input(
                "Password",
                type="password",
                key=f"{key_prefix}_login_password",
            )
            login_button = st.form_submit_button("Login", width="stretch", type="primary")

            if login_button:
                if not email.strip() or not password:
                    st.error("Please enter both your email address and password.")
                elif not render_db_status_banner():
                    pass
                else:
                    learner = authenticate_learner(email, password)
                    if learner:
                        st.session_state.learner = learner
                        st.session_state.missing_skills = []
                        st.session_state.last_skill_gap = None
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")

    with register_tab:
        st.subheader("Create Learner Account")
        with st.form(f"{key_prefix}_register_form"):
            full_name = st.text_input("Full Name", key=f"{key_prefix}_reg_name")
            email = st.text_input("Email Address", key=f"{key_prefix}_reg_email")
            password = st.text_input(
                "Password (minimum 8 characters)",
                type="password",
                key=f"{key_prefix}_reg_password",
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                key=f"{key_prefix}_reg_confirm",
            )
            register_button = st.form_submit_button("Create Account", width="stretch")

            if register_button:
                if not full_name.strip() or not email.strip():
                    st.error("Please enter your full name and email address.")
                elif not is_valid_email(email):
                    st.error("Please enter a valid email address.")
                elif len(password) < 8:
                    st.error("Password must contain at least 8 characters.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, message = register_learner(full_name, email, password)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)


def require_login(page_key="page"):
    """Ensure a learner is authenticated; otherwise show auth UI and stop."""
    init_session_state()

    if st.session_state.learner is None:
        st.warning("Please log in or create a learner account to access this module.")
        render_db_status_banner()
        render_auth_forms(key_prefix=page_key)
        st.stop()

    return st.session_state.learner
