import pandas as pd
import plotly.express as px
import streamlit as st

from modules.auth_ui import require_login
from modules.progress import (
    add_assessment_score,
    build_progress_report_df,
    get_assessment_history,
    get_course_progress,
    get_progress_summary,
    update_course_progress,
)

st.title("📊 Learning Progress Dashboard & Reports")
st.write("Track your enrolled courses, update completion progress, record assessments, and export reports.")

learner = require_login(page_key="progress")
learner_id = learner["learner_id"]

try:
    courses = get_course_progress(learner_id)
    summary = get_progress_summary(learner_id)
    history = get_assessment_history(learner_id)
except Exception as error:
    st.error(f"Unable to retrieve progress data: {error}")
    st.stop()

# ==========================================
# KPI SUMMARY
# ==========================================

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Enrolled", summary["total_courses"])
k2.metric("Completed", summary["completed_courses"])
k3.metric("Ongoing", summary["ongoing_courses"])
k4.metric("Avg Progress", f"{summary['average_progress']}%")
k5.metric(
    "Avg Assessment",
    f"{summary['average_score']}%" if summary["total_assessments"] > 0 else "—",
)

st.divider()

if not courses:
    st.info("You are not enrolled in any courses yet. Visit **Course Recommendations** to enroll.")
    if st.button("Go to Course Recommendations", type="primary"):
        st.switch_page("pages/3_Recommendations.py")
    st.stop()

overview_tab, update_tab, assessment_tab, export_tab = st.tabs([
    "📈 Dashboard & Courses",
    "✏️ Update Progress",
    "📝 Assessments",
    "⬇️ Export Report",
])

# ==========================================
# TAB 1: DASHBOARD & VISUALIZATIONS (Plotly)
# ==========================================

with overview_tab:
    df_courses = pd.DataFrame(courses)

    chart_col1, chart_col2 = st.columns([1.6, 1])

    with chart_col1:
        fig_bar = px.bar(
            df_courses,
            x="course_name",
            y="progress_percent",
            color="status",
            text="progress_percent",
            range_y=[0, 105],
            labels={
                "course_name": "Course",
                "progress_percent": "Progress (%)",
                "status": "Status",
            },
            color_discrete_map={"Completed": "#2ecc71", "In Progress": "#3498db"},
            title="Course Progress Overview",
        )
        fig_bar.update_traces(texttemplate="%{text}%", textposition="outside")
        fig_bar.update_layout(xaxis_tickangle=-25)
        st.plotly_chart(fig_bar, width="stretch")

    with chart_col2:
        status_counts = (
            df_courses["status"]
            .value_counts()
            .reset_index()
        )
        status_counts.columns = ["Status", "Count"]
        fig_pie = px.pie(
            status_counts,
            names="Status",
            values="Count",
            hole=0.5,
            color="Status",
            color_discrete_map={"Completed": "#2ecc71", "In Progress": "#3498db"},
            title="Completed vs. Ongoing",
        )
        st.plotly_chart(fig_pie, width="stretch")

    st.subheader("Ongoing Courses")
    ongoing = [c for c in courses if c["status"] != "Completed"]
    if ongoing:
        st.dataframe(
            pd.DataFrame(ongoing)[
                ["course_name", "difficulty", "duration_hours", "progress_percent", "status"]
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("All enrolled courses are completed! Great job!")

    st.subheader("Completed Courses")
    completed = [c for c in courses if c["status"] == "Completed"]
    if completed:
        st.dataframe(
            pd.DataFrame(completed)[
                ["course_name", "difficulty", "duration_hours", "progress_percent", "status", "completed_at"]
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No completed courses yet. Reach 100% progress to mark a course as completed.")

    if history:
        st.divider()
        st.subheader("Assessment Performance")
        history_df = pd.DataFrame(history)
        fig_scores = px.bar(
            history_df,
            x="course_name",
            y="percentage",
            color="assessment_title",
            text="percentage",
            range_y=[0, 105],
            labels={
                "course_name": "Course",
                "percentage": "Score (%)",
                "assessment_title": "Assessment",
            },
            title="Assessment Scores (%)",
        )
        fig_scores.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig_scores, width="stretch")

# ==========================================
# TAB 2: UPDATE COURSE PROGRESS
# ==========================================

with update_tab:
    st.subheader("Update Course Progress")
    st.caption("Setting progress to **100%** automatically marks the course as **Completed**.")

    with st.form("progress_form"):
        selected_course = st.selectbox(
            "Select Enrolled Course",
            options=courses,
            format_func=lambda c: f"{c['course_name']} (Current: {c['progress_percent']}% — {c['status']})",
            key="progress_course_select",
        )
        new_progress = st.slider(
            "Progress Percentage",
            min_value=0,
            max_value=100,
            value=int(selected_course["progress_percent"]),
        )
        update_button = st.form_submit_button("Update Progress", type="primary")

        if update_button:
            try:
                new_status = update_course_progress(
                    selected_course["enrollment_id"],
                    new_progress,
                    learner_id=learner_id,
                )
                st.success(
                    f"Updated **{selected_course['course_name']}** to **{new_progress}%** ({new_status})."
                )
                st.rerun()
            except Exception as error:
                st.error(str(error))

# ==========================================
# TAB 3: RECORD & VIEW ASSESSMENTS
# ==========================================

with assessment_tab:
    st.subheader("Record Assessment Score")

    with st.form("assessment_form"):
        selected_assessment_course = st.selectbox(
            "Select Enrolled Course",
            options=courses,
            format_func=lambda c: f"{c['course_name']} ({c['status']})",
            key="assessment_course_select",
        )
        assessment_title = st.text_input(
            "Assessment Title",
            value="Module Quiz",
            placeholder="e.g., Midterm Quiz, Final Project",
        )
        s1, s2 = st.columns(2)
        with s1:
            score = st.number_input("Obtained Score", min_value=0.0, value=80.0, step=1.0)
        with s2:
            max_score = st.number_input("Maximum Score", min_value=1.0, value=100.0, step=1.0)

        save_button = st.form_submit_button("Save Assessment Score", type="primary")

        if save_button:
            try:
                add_assessment_score(
                    selected_assessment_course["enrollment_id"],
                    score,
                    max_score,
                    learner_id=learner_id,
                    assessment_title=assessment_title,
                )
                st.success("Assessment score recorded successfully!")
                st.rerun()
            except Exception as error:
                st.error(str(error))

    st.divider()
    st.subheader("Assessment History")
    if history:
        history_df = pd.DataFrame(history)[
            ["course_name", "assessment_title", "score", "max_score", "percentage", "assessed_at"]
        ]
        st.dataframe(history_df, width="stretch", hide_index=True)
    else:
        st.info("No assessment scores recorded yet.")

# ==========================================
# TAB 4: REPORT EXPORT
# ==========================================

with export_tab:
    st.subheader("Export Learning Reports")

    report_df = build_progress_report_df(learner_id)
    st.markdown("**Course Progress Summary Report**")
    st.dataframe(report_df, width="stretch", hide_index=True)

    st.download_button(
        label="⬇️ Download Course Progress Report (CSV)",
        data=report_df.to_csv(index=False).encode("utf-8"),
        file_name=f"learning_progress_report_learner_{learner_id}.csv",
        mime="text/csv",
        type="primary",
    )

    if history:
        st.divider()
        st.markdown("**Assessment History Report**")
        history_export_df = pd.DataFrame(history)[
            ["course_name", "assessment_title", "score", "max_score", "percentage", "assessed_at"]
        ]
        st.download_button(
            label="⬇️ Download Assessment History (CSV)",
            data=history_export_df.to_csv(index=False).encode("utf-8"),
            file_name=f"assessment_history_learner_{learner_id}.csv",
            mime="text/csv",
        )
