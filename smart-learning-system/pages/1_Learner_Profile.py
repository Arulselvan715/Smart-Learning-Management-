import streamlit as st

from modules.auth_ui import require_login
from modules.learner import (
    VALID_EXPERIENCE_LEVELS,
    VALID_PROFICIENCY_LEVELS,
    add_learner_skill,
    get_available_skills,
    get_job_roles,
    get_learner_profile,
    get_learner_skills,
    remove_learner_skill,
    update_learner_profile,
    update_skill_level,
)

st.title("👤 Learner Management")
st.caption("Manage your learner profile, current skills, and target career role.")

learner = require_login(page_key="profile")
learner_id = learner["learner_id"]

profile = get_learner_profile(learner_id)
if profile is None:
    st.error("Unable to load learner profile. Please check your database connection or log in again.")
    st.stop()

st.success(f"Signed in as **{profile['full_name']}** ({profile['email']})")

# ==========================================
# PROFILE DETAILS & TARGET JOB ROLE
# ==========================================

st.subheader("📝 My Profile")

roles = get_job_roles()
role_names = [role["role_name"] for role in roles]
role_ids = [role["role_id"] for role in roles]

current_role_index = 0
if profile.get("target_role_id") in role_ids:
    current_role_index = role_ids.index(profile["target_role_id"]) + 1

current_exp = profile.get("experience_level") or "Beginner"
exp_index = (
    list(VALID_EXPERIENCE_LEVELS).index(current_exp)
    if current_exp in VALID_EXPERIENCE_LEVELS
    else 0
)

with st.form("profile_form"):
    col1, col2 = st.columns(2)
    with col1:
        updated_name = st.text_input("Full Name", value=profile["full_name"])
        st.text_input("Email Address", value=profile["email"], disabled=True)

    with col2:
        selected_role = st.selectbox(
            "Target Job Role",
            options=["Not Selected"] + role_names,
            index=current_role_index,
        )
        experience_level = st.selectbox(
            "Experience Level",
            options=list(VALID_EXPERIENCE_LEVELS),
            index=exp_index,
        )

    bio = st.text_area(
        "Short Bio / Career Goal",
        value=profile.get("bio") or "",
        placeholder="Briefly describe your background and career objective...",
        height=90,
    )

    save_profile = st.form_submit_button("Save Profile", type="primary")

    if save_profile:
        if not updated_name.strip():
            st.error("Full name cannot be empty.")
        else:
            target_role_id = None
            if selected_role != "Not Selected":
                target_role_id = role_ids[role_names.index(selected_role)]

            success = update_learner_profile(
                learner_id,
                updated_name,
                target_role_id,
                bio=bio,
                experience_level=experience_level,
            )

            if success:
                st.session_state.learner["full_name"] = updated_name.strip()
                st.session_state.learner["target_role_id"] = target_role_id
                st.session_state.missing_skills = []
                st.session_state.last_skill_gap = None
                st.success("Profile updated successfully!")
                st.rerun()
            else:
                st.error("Profile update failed. Please try again.")

if profile.get("role_name"):
    st.info(
        f"🎯 **Target Role:** {profile['role_name']}"
        + (f" — {profile['role_description']}" if profile.get("role_description") else "")
    )
else:
    st.warning("Select a **Target Job Role** above so we can analyze your skill gaps.")

st.divider()

# ==========================================
# CURRENT SKILLS LIST (VIEW / DELETE)
# ==========================================

st.subheader("💻 My Current Skills")

skills = get_learner_skills(learner_id)

if skills:
    for skill in skills:
        col1, col2, col3 = st.columns([3, 2, 1])
        with col1:
            st.write(f"**{skill['skill_name']}**")
            if skill.get("category"):
                st.caption(skill["category"])
        with col2:
            st.write(skill["proficiency_level"])
        with col3:
            if st.button("🗑️ Delete", key=f"remove_{skill['skill_id']}"):
                if remove_learner_skill(learner_id, skill["skill_id"]):
                    st.session_state.missing_skills = []
                    st.session_state.last_skill_gap = None
                    st.success(f"Removed '{skill['skill_name']}'.")
                    st.rerun()
                else:
                    st.error("Unable to remove skill.")
else:
    st.info("You haven't added any skills yet. Add your existing skills below.")

st.divider()

# ==========================================
# ADD & UPDATE SKILLS
# ==========================================

add_col, edit_col = st.columns(2)

with add_col:
    st.markdown("### ➕ Add New Skill")

    available_skills = get_available_skills()
    existing_skill_names = {s["skill_name"].lower() for s in skills}
    skill_options = [
        s["skill_name"]
        for s in available_skills
        if s["skill_name"].lower() not in existing_skill_names
    ]

    with st.form("add_skill_form"):
        selected_preset = st.selectbox(
            "Choose from Catalogue",
            options=["-- Custom skill --"] + skill_options,
        )
        custom_skill_name = st.text_input(
            "Or Enter a Custom Skill",
            placeholder="Example: Python, SQL, Statistics",
        )
        proficiency = st.selectbox(
            "Proficiency Level",
            options=list(VALID_PROFICIENCY_LEVELS),
        )
        add_button = st.form_submit_button("Add Skill", width="stretch")

        if add_button:
            skill_to_add = (
                custom_skill_name.strip()
                if selected_preset == "-- Custom skill --"
                else selected_preset
            )
            if not skill_to_add:
                st.error("Select a skill from the catalogue or type a custom skill name.")
            else:
                success, message = add_learner_skill(
                    learner_id,
                    skill_to_add,
                    proficiency,
                )
                if success:
                    st.session_state.missing_skills = []
                    st.session_state.last_skill_gap = None
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

with edit_col:
    st.markdown("### ✏️ Update Skill Proficiency")

    if skills:
        with st.form("update_skill_form"):
            selected_skill = st.selectbox(
                "Select Skill",
                options=skills,
                format_func=lambda skill: f"{skill['skill_name']} ({skill['proficiency_level']})",
            )
            current_level_index = list(VALID_PROFICIENCY_LEVELS).index(
                selected_skill["proficiency_level"]
            )
            new_level = st.selectbox(
                "New Proficiency Level",
                options=list(VALID_PROFICIENCY_LEVELS),
                index=current_level_index,
                key="new_proficiency",
            )
            update_btn = st.form_submit_button("Update Skill Level", width="stretch")

            if update_btn:
                if new_level == selected_skill["proficiency_level"]:
                    st.info("That skill is already set to this proficiency level.")
                elif update_skill_level(learner_id, selected_skill["skill_id"], new_level):
                    st.success(f"Updated '{selected_skill['skill_name']}' to {new_level}.")
                    st.rerun()
                else:
                    st.error("Unable to update skill level.")
    else:
        st.info("Add a skill first to edit its proficiency level.")

st.divider()
if st.button("Next: Analyze Skill Gap →", type="primary"):
    st.switch_page("pages/2_Skill_Gap.py")
