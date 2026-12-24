
import streamlit as st

from modules.learner import (
    register_learner,
    authenticate_learner,
    get_learner_profile,
    update_learner_profile,
    get_job_roles,
    get_learner_skills,
    add_learner_skill,
    update_skill_level,
    remove_learner_skill
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.title("👨‍🎓 Learner Management")
st.caption("Manage your learner profile, skills and career goals.")

# Initialize session state
if "learner" not in st.session_state:
    st.session_state.learner = None


# ==========================================
# REGISTRATION AND LOGIN
# ==========================================

if st.session_state.learner is None:

    register_tab, login_tab = st.tabs(
        ["📝 Register", "🔐 Login"]
    )

    # REGISTRATION
    with register_tab:

        st.subheader("Create Learner Account")

        with st.form("registration_form"):

            full_name = st.text_input("Full Name")
            email = st.text_input("Email Address")
            password = st.text_input(
                "Password",
                type="password"
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

            if register_button:

                if not full_name.strip() or not email.strip():
                    st.error("Please enter your name and email.")

                elif password != confirm_password:
                    st.error("Passwords do not match.")

                else:
                    success, message = register_learner(
                        full_name,
                        email,
                        password
                    )

                    if success:
                        st.success(message)
                    else:
                        st.error(message)

    # LOGIN
    with login_tab:

        st.subheader("Learner Login")

        with st.form("login_form"):

            email = st.text_input("Email Address")
            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

            if login_button:

                learner = authenticate_learner(
                    email,
                    password
                )

                if learner:
                    st.session_state.learner = learner
                    st.success("Login successful!")
                    st.rerun()

                else:
                    st.error("Invalid email or password.")


# ==========================================
# LEARNER DASHBOARD
# ==========================================

else:

    learner_id = st.session_state.learner["learner_id"]

    profile = get_learner_profile(learner_id)

    if profile is None:
        st.error("Unable to load learner profile.")

        if st.button("Logout"):
            st.session_state.learner = None
            st.rerun()

        st.stop()

    st.success(
        f"Welcome, {profile['full_name']}!"
    )

    # Logout
    if st.button("Logout", key="logout_button"):
        st.session_state.learner = None
        st.rerun()

    st.divider()

    # ======================================
    # PROFILE INFORMATION
    # ======================================

    st.subheader("👤 My Profile")

    with st.form("profile_form"):

        updated_name = st.text_input(
            "Full Name",
            value=profile["full_name"]
        )

        st.text_input(
            "Email Address",
            value=profile["email"],
            disabled=True
        )

        roles = get_job_roles()

        role_names = [
            role["role_name"] for role in roles
        ]

        role_ids = [
            role["role_id"] for role in roles
        ]

        current_role_index = 0

        if profile["target_role_id"] in role_ids:
            current_role_index = (
                role_ids.index(profile["target_role_id"]) + 1
            )

        selected_role = st.selectbox(
            "Target Job Role",
            options=["Not Selected"] + role_names,
            index=current_role_index
        )

        save_profile = st.form_submit_button(
            "Save Profile"
        )

        if save_profile:

            if not updated_name.strip():
                st.error("Name cannot be empty.")

            else:
                target_role_id = None

                if selected_role != "Not Selected":
                    target_role_id = role_ids[
                        role_names.index(selected_role)
                    ]

                success = update_learner_profile(
                    learner_id,
                    updated_name,
                    target_role_id
                )

                if success:
                    st.success("Profile updated successfully!")
                    st.rerun()
                else:
                    st.error("Profile update failed.")

    st.divider()

    # ======================================
    # SKILL MANAGEMENT
    # ======================================

    st.subheader("💻 My Current Skills")

    skills = get_learner_skills(learner_id)

    if skills:

        for skill in skills:

            col1, col2, col3 = st.columns(
                [3, 2, 1]
            )

            with col1:
                st.write(f"**{skill['skill_name']}**")

            with col2:
                st.caption(
                    skill["proficiency_level"]
                )

            with col3:
                if st.button(
                    "🗑️",
                    key=f"remove_{skill['skill_id']}"
                ):

                    success = remove_learner_skill(
                        learner_id,
                        skill["skill_id"]
                    )

                    if success:
                        st.success("Skill removed.")
                        st.rerun()
                    else:
                        st.error("Unable to remove skill.")

    else:
        st.info("You haven't added any skills yet.")

    # Add new skill
    st.markdown("### ➕ Add New Skill")

    with st.form("add_skill_form"):

        skill_name = st.text_input(
            "Skill Name",
            placeholder="Example: Python, SQL, Statistics"
        )

        proficiency = st.selectbox(
            "Proficiency Level",
            ["Beginner", "Intermediate", "Advanced"]
        )

        add_button = st.form_submit_button(
            "Add Skill"
        )

        if add_button:

            success, message = add_learner_skill(
                learner_id,
                skill_name,
                proficiency
            )

            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    # Update proficiency
    st.markdown("### ✏️ Update Skill Level")

    if skills:

        selected_skill = st.selectbox(
            "Select Skill",
            options=skills,
            format_func=lambda skill: skill["skill_name"]
        )

        new_level = st.selectbox(
            "New Proficiency Level",
            ["Beginner", "Intermediate", "Advanced"],
            key="new_proficiency"
        )

        if st.button("Update Skill Level"):

            success = update_skill_level(
                learner_id,
                selected_skill["skill_id"],
                new_level
            )

            if success:
                st.success("Skill level updated!")
                st.rerun()
            else:
                st.error("No change made or update failed.")

    st.divider()

    st.caption(
        "Smart Learning Management & Skill Recommendation Platform"
    )
