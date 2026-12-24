import pandas as pd
import plotly.express as px
import streamlit as st

from modules.auth_ui import require_login
from modules.learner import get_learner_profile, get_learner_skills, update_target_role
from modules.skill_gap import (
    analyze_learner_skill_gap,
    get_all_job_roles,
    get_required_skills_for_role,
)

st.title("🎯 Skill Gap Analysis")
st.write("Compare your saved profile skills against the required skills for your target job role.")

learner = require_login(page_key="skill_gap")
learner_id = learner["learner_id"]

profile = get_learner_profile(learner_id)
if profile is None:
    st.error("Unable to load your learner profile from the database.")
    st.stop()

roles = get_all_job_roles()
if not roles:
    st.error("No job roles found in the database. Make sure `database/schema.sql` has been initialized.")
    st.stop()

role_map = {role["role_name"]: role for role in roles}
role_names = list(role_map.keys())

current_role_name = profile.get("role_name")
default_index = role_names.index(current_role_name) if current_role_name in role_names else 0

# Target role selector synced with the learners table
col_role, col_btn = st.columns([3, 1])
with col_role:
    selected_role_name = st.selectbox(
        "Target Job Role",
        options=role_names,
        index=default_index,
    )
with col_btn:
    st.write("")
    st.write("")
    save_role = st.button("Save as My Target Role", width="stretch")

selected_role = role_map[selected_role_name]
if save_role:
    ok, msg = update_target_role(learner_id, selected_role["role_id"])
    if ok:
        st.session_state.learner["target_role_id"] = selected_role["role_id"]
        st.success(msg)
        st.rerun()
    else:
        st.error(msg)

if selected_role.get("description"):
    st.caption(selected_role["description"])

# Show learner's current skills from database
learner_skills = get_learner_skills(learner_id)
with st.expander(f"Your Saved Skills ({len(learner_skills)})", expanded=False):
    if learner_skills:
        st.write(
            ", ".join(
                f"{s['skill_name']} ({s['proficiency_level']})"
                for s in learner_skills
            )
        )
    else:
        st.info("You have not added any skills yet. Add them in Learner Profile.")

# Run live skill gap analysis against MySQL
result = analyze_learner_skill_gap(learner_id, role_id=selected_role["role_id"])
if result is None:
    st.error("Unable to perform skill gap analysis. Please check your database connection.")
    st.stop()

# Share results with Course Recommendations module via session state
st.session_state.missing_skills = result["missing_skills"]
st.session_state.last_skill_gap = result

st.divider()
st.subheader(f"Results for {result['role_name']}")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Required Skills", result["total_skills"])
m2.metric("Matched Skills", result["matched_skills"])
m3.metric("Missing Skills", len(result["missing_skills"]))
m4.metric("Skill Match", f"{result['completion_percentage']}%")

st.progress(min(max(result["completion_percentage"] / 100.0, 0.0), 1.0))

# Matched vs Missing breakdown
col_matched, col_missing = st.columns(2)

with col_matched:
    st.subheader("✅ Matched Skills")
    if result["matched_skills_list"]:
        for skill in result["matched_skills_list"]:
            prof = result.get("proficiency_map", {}).get(skill.lower(), "")
            label = f"{skill} — {prof}" if prof else skill
            st.success(label)
    else:
        st.info("No matching skills yet for this role.")

with col_missing:
    st.subheader("⚠️ Missing Skills")
    if result["missing_skills"]:
        for skill in result["missing_skills"]:
            st.warning(skill)
    else:
        st.success("Congratulations! You have all required skills for this role.")

# Visual chart using Plotly
st.divider()
st.subheader("Skill Readiness Breakdown")

chart_df = pd.DataFrame([
    {"Status": "Matched", "Count": result["matched_skills"]},
    {"Status": "Missing", "Count": len(result["missing_skills"])},
])

fig = px.pie(
    chart_df,
    names="Status",
    values="Count",
    hole=0.5,
    color="Status",
    color_discrete_map={"Matched": "#2ecc71", "Missing": "#f39c12"},
    title=f"Skill Match for {result['role_name']}",
)
st.plotly_chart(fig, width="stretch")

# Detailed role skill requirements table
required_details = get_required_skills_for_role(selected_role["role_id"])
if required_details:
    matched_lower = {s.lower() for s in result["matched_skills_list"]}
    table_rows = [
        {
            "Skill": row["skill_name"],
            "Category": row["category"],
            "Importance": row["importance"],
            "Status": "Matched" if row["skill_name"].lower() in matched_lower else "Missing",
        }
        for row in required_details
    ]
    st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

st.divider()
nav1, nav2 = st.columns(2)
with nav1:
    if st.button("← Update Skills in Profile", width="stretch"):
        st.switch_page("pages/1_Learner_Profile.py")
with nav2:
    if st.button("Next: View Course Recommendations →", type="primary", width="stretch"):
        st.switch_page("pages/3_Recommendations.py")
