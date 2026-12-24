
import streamlit as st
import pandas as pd

from modules.progress import (
    get_course_progress,
    update_course_progress,
    add_assessment_score,
    get_assessment_history,
    get_progress_summary
)


st.set_page_config(
    page_title="Progress & Reports",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Learning Progress Dashboard")

st.write("Track your learning progress and assessment performance.")

# Learner selection
learner_id = st.number_input(
    "Enter Learner ID",
    min_value=1,
    step=1,
    key="learner_id"
)

if st.button("View Dashboard"):

    try:
        courses = get_course_progress(learner_id)
        summary = get_progress_summary(learner_id)

        st.subheader("Learning Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Courses",
            summary["total_courses"]
        )

        col2.metric(
            "Completed Courses",
            summary["completed_courses"]
        )

        col3.metric(
            "Average Progress",
            f'{summary["average_progress"]}%'
        )

        st.divider()

        # Course progress
        st.subheader("Course Progress")

        if courses:

            df = pd.DataFrame(courses)

            st.dataframe(
                df[
                    [
                        "course_name",
                        "progress_percent",
                        "status"
                    ]
                ],
                use_container_width=True
            )

            st.bar_chart(
                df.set_index("course_name")["progress_percent"]
            )

        else:
            st.info("No enrolled courses found.")

        st.divider()

        # Assessment history
        st.subheader("Assessment History")

        history = get_assessment_history(learner_id)

        if history:
            history_df = pd.DataFrame(history)

            history_df["Percentage"] = (
                history_df["score"]
                / history_df["max_score"]
                * 100
            ).round(2)

            st.dataframe(
                history_df,
                use_container_width=True
            )

        else:
            st.info("No assessment records found.")

    except Exception as e:
        st.error(f"Unable to retrieve progress: {e}")


# Update progress section
st.divider()

st.subheader("Update Course Progress")

with st.form("progress_form"):

    enrollment_id = st.number_input(
        "Enrollment ID",
        min_value=1,
        step=1,
        key="progress_enrollment_id"
    )

    progress = st.slider(
        "Progress Percentage",
        min_value=0,
        max_value=100,
        value=0
    )

    update_button = st.form_submit_button("Update Progress")

    if update_button:

        try:
            update_course_progress(enrollment_id, progress)

            st.success("Course progress updated successfully!")

        except Exception as e:
            st.error(str(e))


# Assessment section
st.divider()

st.subheader("Record Assessment Score")

with st.form("assessment_form"):

    assessment_enrollment_id = st.number_input(
        "Assessment Enrollment ID",
        min_value=1,
        step=1,
        key="assessment_enrollment_id"
    )

    score = st.number_input(
        "Obtained Score",
        min_value=0.0,
        value=0.0
    )

    max_score = st.number_input(
        "Maximum Score",
        min_value=1.0,
        value=100.0
    )

    save_button = st.form_submit_button("Save Assessment")

    if save_button:

        try:
            add_assessment_score(
                assessment_enrollment_id,
                score,
                max_score
            )

            st.success("Assessment score saved successfully!")

        except Exception as e:
            st.error(str(e))
