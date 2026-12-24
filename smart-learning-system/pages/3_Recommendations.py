import streamlit as st

from modules.auth_ui import require_login
from modules.recommendation import (
    calculate_total_duration,
    enroll_in_course,
    filter_courses,
    generate_learning_path,
    get_all_courses,
    get_learner_enrollment_status_map,
    recommend_courses,
)
from modules.skill_gap import analyze_learner_skill_gap

st.title("📚 Course Recommendation Engine")
st.write("Discover courses mapped to your missing skills and enroll with one click.")

learner = require_login(page_key="recommendations")
learner_id = learner["learner_id"]

# Compute missing skills directly from database so page works even after refresh
gap = analyze_learner_skill_gap(learner_id)
if gap and gap.get("role_id"):
    missing_skills = gap["missing_skills"]
    st.session_state.missing_skills = missing_skills
    st.session_state.last_skill_gap = gap
    st.info(
        f"🎯 Target Role: **{gap['role_name']}** | "
        f"Skill Match: **{gap['completion_percentage']}%**"
    )
else:
    missing_skills = st.session_state.get("missing_skills", [])
    if not missing_skills:
        st.warning(
            "You haven't selected a target job role yet. "
            "Set your target role in **Learner Profile** or **Skill Gap Analysis** "
            "to receive automatic recommendations."
        )
        if st.button("Go to Skill Gap Analysis"):
            st.switch_page("pages/2_Skill_Gap.py")

enrollment_status_map = get_learner_enrollment_status_map(learner_id)


def render_course_card(course, key_prefix):
    course_id = course["course_id"]
    status = enrollment_status_map.get(course_id)

    with st.container(border=True):
        header_col, action_col = st.columns([3.5, 1.5])
        with header_col:
            st.subheader(course["course_name"])
            st.write(course["description"])
        with action_col:
            st.write("")
            if status == "Completed":
                st.success("✅ Completed")
            elif status == "In Progress":
                st.info("📘 Enrolled")
            else:
                if st.button(
                    "➕ Enroll Now",
                    key=f"{key_prefix}_enroll_{course_id}",
                    type="primary",
                    width="stretch",
                ):
                    ok, msg = enroll_in_course(learner_id, course_id)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.warning(msg)

        c1, c2, c3 = st.columns(3)
        c1.write(f"🎯 **Skill:** {course['skill']}")
        c2.write(f"📊 **Difficulty:** {course['difficulty']}")
        c3.write(f"⏱️ **Duration:** {course['duration_hours']} hours")


# Recommended courses section
if missing_skills:
    st.subheader("Your Missing Skills")
    st.write(", ".join(missing_skills))

    recommended_courses = recommend_courses(missing_skills, learner_id=learner_id)

    st.divider()
    st.subheader("🎯 Recommended Courses")

    if recommended_courses:
        difficulty = st.selectbox(
            "Filter by Difficulty",
            ["All", "Beginner", "Intermediate", "Advanced"],
        )

        filtered_courses = filter_courses(recommended_courses, difficulty)

        if filtered_courses:
            for course in filtered_courses:
                render_course_card(course, key_prefix="rec")
        else:
            st.info("No recommended courses match this difficulty level.")

        st.divider()
        st.subheader("🛣️ Your Personalized Learning Path")

        learning_path = generate_learning_path(recommended_courses)
        for index, course in enumerate(learning_path, start=1):
            status_tag = (
                f" — *{enrollment_status_map[course['course_id']]}*"
                if course["course_id"] in enrollment_status_map
                else ""
            )
            st.write(
                f"{index}. **{course['course_name']}** "
                f"({course['difficulty']}, {course['duration_hours']} hrs){status_tag}"
            )

        total_duration = calculate_total_duration(recommended_courses)
        st.success(f"Total Recommended Learning Duration: **{total_duration} hours**")
    else:
        st.warning("No courses in the catalogue are mapped to your current missing skills yet.")

elif gap and gap.get("role_id"):
    st.success("🎉 You have no missing skills for your target job role! Browse the full catalogue below to keep learning.")

# Full Course Catalogue expander
st.divider()
all_courses = get_all_courses()
with st.expander(f"📖 Browse Full Course Catalogue ({len(all_courses)} courses)", expanded=not bool(missing_skills)):
    catalogue_difficulty = st.selectbox(
        "Filter Catalogue by Difficulty",
        ["All", "Beginner", "Intermediate", "Advanced"],
        key="catalogue_difficulty",
    )
    for course in filter_courses(all_courses, catalogue_difficulty):
        render_course_card(course, key_prefix="cat")

st.divider()
if st.button("Next: Track Progress & Reports →", type="primary"):
    st.switch_page("pages/4_Progress_Reports.py")
