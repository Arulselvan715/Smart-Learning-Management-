import streamlit as st

from modules.auth_ui import (
    init_session_state,
    render_auth_forms,
    render_db_status_banner,
    render_sidebar,
)
from modules.learner import get_learner_profile, get_learner_skills
from modules.progress import get_progress_summary
from modules.skill_gap import analyze_learner_skill_gap

st.set_page_config(
    page_title="Smart Learning Platform",
    page_icon="🎓",
    layout="wide",
)

init_session_state()


def render_home_page():
    st.title("🎓 Smart Learning Management System")
    st.subheader("Learn Smart. Identify Skills. Build Your Career.")

    st.write(
        "A unified platform that helps learners identify their skill gaps, "
        "discover relevant courses, enroll, and monitor their learning progress "
        "based on their target career role."
    )

    db_ok = render_db_status_banner()
    learner = st.session_state.get("learner")

    st.divider()

    if learner is None:
        left_col, right_col = st.columns([1.15, 1])

        with left_col:
            st.subheader("How the Platform Works")
            st.markdown(
                """
                1. **Register & Log In** to your learner account.
                2. **Complete Your Profile**, add current skills, and pick a target job role.
                3. **Analyze Skill Gaps** to see matched vs. missing skills and match %.
                4. **Get Course Recommendations** mapped directly to missing skills and enroll.
                5. **Track Progress & Assessments** with interactive Plotly charts and CSV reports.
                """
            )

            col1, col2 = st.columns(2)
            with col1:
                st.info("**👤 Learner Management**\n\nProfiles, skills, and target career roles.")
                st.info("**🎯 Skill Gap Analysis**\n\nCompare current skills with job role requirements.")
            with col2:
                st.info("**📚 Course Recommendations**\n\nTailored courses and one-click enrollment.")
                st.info("**📊 Progress & Reports**\n\nProgress updates, assessments, charts, and exports.")

        with right_col:
            render_auth_forms(key_prefix="home")

    else:
        learner_id = learner["learner_id"]
        profile = get_learner_profile(learner_id) if db_ok else None
        skills = get_learner_skills(learner_id) if db_ok else []
        gap = analyze_learner_skill_gap(learner_id) if db_ok else None

        progress_summary = {
            "total_courses": 0,
            "completed_courses": 0,
            "average_progress": 0.0,
        }
        if db_ok:
            try:
                progress_summary = get_progress_summary(learner_id)
            except Exception:
                pass

        display_name = profile["full_name"] if profile else learner["full_name"]
        role_name = profile["role_name"] if profile and profile.get("role_name") else "Not Selected"

        st.success(f"Welcome back, **{display_name}**! Your target role is **{role_name}**.")

        # Top KPI strip
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Skills Added", len(skills))
        k2.metric(
            "Role Skill Match",
            f"{gap['completion_percentage']}%" if gap and gap.get("role_id") else "—",
        )
        k3.metric("Enrolled Courses", progress_summary["total_courses"])
        k4.metric("Completed Courses", progress_summary["completed_courses"])

        st.divider()
        st.subheader("Your Learning Workflow")

        has_role = bool(profile and profile.get("target_role_id"))
        has_skills = len(skills) > 0
        has_enrolled = progress_summary["total_courses"] > 0
        has_completed = progress_summary["completed_courses"] > 0

        steps = [
            (
                "1. Learner Profile & Skills",
                "✅ Completed" if (has_role and has_skills) else "⏳ Next Step",
                "Manage your profile, proficiency levels, and target job role.",
                profile_page,
                "Open Learner Profile",
            ),
            (
                "2. Skill Gap Analysis",
                f"🎯 {gap['completion_percentage']}% Match" if (gap and gap.get("role_id")) else "⏳ Select Role First",
                "Compare your skills with required skills for your career role.",
                skill_gap_page,
                "Analyze Skill Gap",
            ),
            (
                "3. Course Recommendations",
                f"📚 {len(gap['missing_skills'])} Missing Skills" if (gap and gap.get("missing_skills")) else "✅ Ready / Enrol Anytime",
                "Explore courses mapped to your missing skills and enroll.",
                recommendations_page,
                "View Recommendations",
            ),
            (
                "4. Progress & Reports",
                f"🏆 {progress_summary['completed_courses']}/{progress_summary['total_courses']} Completed" if has_enrolled else "⏳ Enroll First",
                "Update progress, record assessment scores, view charts, and export CSV.",
                progress_page,
                "Open Dashboard",
            ),
        ]

        c1, c2 = st.columns(2)
        for idx, (title, badge, desc, page_ref, btn_label) in enumerate(steps):
            with (c1 if idx % 2 == 0 else c2):
                with st.container(border=True):
                    st.markdown(f"#### {title}")
                    st.caption(badge)
                    st.write(desc)
                    if st.button(btn_label, key=f"home_nav_{idx}", width="stretch"):
                        st.switch_page(page_ref)


home_page = st.Page(render_home_page, title="Home", icon="🏠", default=True)
profile_page = st.Page("pages/1_Learner_Profile.py", title="Learner Profile", icon="👤")
skill_gap_page = st.Page("pages/2_Skill_Gap.py", title="Skill Gap Analysis", icon="🎯")
recommendations_page = st.Page("pages/3_Recommendations.py", title="Course Recommendations", icon="📚")
progress_page = st.Page("pages/4_Progress_Reports.py", title="Progress & Reports", icon="📊")

render_sidebar()

navigation = st.navigation(
    [
        home_page,
        profile_page,
        skill_gap_page,
        recommendations_page,
        progress_page,
    ]
)

navigation.run()
