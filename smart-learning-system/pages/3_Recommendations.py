
import streamlit as st

from modules.recommendation import (
    get_all_courses,
    recommend_courses,
    filter_courses,
    generate_learning_path,
    calculate_total_duration
)


st.set_page_config(
    page_title="Course Recommendations",
    page_icon="📚",
    layout="wide"
)


st.title("📚 Course Recommendation Engine")

st.write(
    "Get personalized course recommendations "
    "based on your missing skills."
)


# Get missing skills from Skill Gap module

missing_skills = st.session_state.get("missing_skills", [])


# Allow manual input if Skill Gap module is not integrated

if not missing_skills:

    st.warning("No missing skills received from Skill Gap Analysis.")

    manual_skills = st.text_input(
        "Enter missing skills separated by commas",
        placeholder="Statistics, Power BI"
    )

    if manual_skills:

        missing_skills = [
            skill.strip()
            for skill in manual_skills.split(",")
            if skill.strip()
        ]


# Show recommendations

if missing_skills:

    st.subheader("Your Missing Skills")

    st.write(", ".join(missing_skills))

    # Generate recommendations

    recommended_courses = recommend_courses(missing_skills)

    st.divider()

    st.subheader("🎯 Recommended Courses")

    if recommended_courses:

        difficulty = st.selectbox(
            "Filter by Difficulty",
            ["All", "Beginner", "Intermediate", "Advanced"]
        )

        filtered_courses = filter_courses(
            recommended_courses,
            difficulty
        )

        if filtered_courses:

            for course in filtered_courses:

                with st.container(border=True):

                    st.subheader(course["name"])

                    st.write(course["description"])

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write(
                            "🎯 Skill:",
                            course["skill"]
                        )

                    with col2:
                        st.write(
                            "📊 Difficulty:",
                            course["difficulty"]
                        )

                    st.write(
                        "⏱️ Duration:",
                        course["duration"],
                        "hours"
                    )

        else:
            st.info("No courses available for this difficulty.")

        # Learning Path

        st.divider()

        st.subheader("🛣️ Your Personalized Learning Path")

        learning_path = generate_learning_path(
            recommended_courses
        )

        for index, course in enumerate(learning_path, start=1):

            st.write(
                f"{index}. **{course['name']}** "
                f"({course['difficulty']}) - "
                f"{course['duration']} hours"
            )

        # Total Duration

        total_duration = calculate_total_duration(
            recommended_courses
        )

        st.success(
            f"Total Learning Duration: {total_duration} hours"
        )

    else:

        st.warning(
            "No courses found for your missing skills."
        )


else:

    st.info(
        "Enter your missing skills to get course recommendations."
    )


# Display all available courses

with st.expander("View All Available Courses"):

    for course in get_all_courses():

        st.write(
            f"**{course['name']}** - "
            f"{course['skill']} - "
            f"{course['difficulty']} - "
            f"{course['duration']} hours"
        )
