
import streamlit as st
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from modules.skill_gap import calculate_skill_gap

st.title("Skill Gap Analysis")

st.write("Compare your current skills with your target job role.")

job_roles = {
    "Data Analyst": [
        "Python",
        "SQL",
        "Statistics",
        "Power BI",
        "Excel"
    ],
    "Python Developer": [
        "Python",
        "OOP",
        "Django",
        "SQL",
        "Git"
    ],
    "Cybersecurity Analyst": [
        "Networking",
        "Linux",
        "Python",
        "Security",
        "Cryptography"
    ],
    "Web Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "SQL"
    ]
}

current_skills = st.multiselect(
    "Select your current skills",
    [
        "Python",
        "SQL",
        "Statistics",
        "Power BI",
        "Excel",
        "OOP",
        "Django",
        "Git",
        "Networking",
        "Linux",
        "Security",
        "Cryptography",
        "HTML",
        "CSS",
        "JavaScript",
        "React"
    ]
)

target_role = st.selectbox(
    "Select your target job role",
    list(job_roles.keys())
)

if st.button("Analyze Skill Gap"):

    required_skills = job_roles[target_role]

    result = calculate_skill_gap(
        current_skills,
        required_skills
    )

    st.subheader("Skill Gap Results")

    st.write("Target Role:", target_role)

    st.write("Required Skills:", result["required_skills"])

    st.write("Matched Skills:", result["matched_skills"])

    st.write("Total Skills:", result["total_skills"])

    st.progress(
        result["completion_percentage"] / 100
    )

    st.write(
        "Skill Match:",
        str(result["completion_percentage"]) + "%"
    )

    st.subheader("Missing Skills")

    if result["missing_skills"]:
        for skill in result["missing_skills"]:
            st.warning(skill)
    else:
        st.success("You have all the required skills!")
