
import streamlit as st

st.set_page_config(
    page_title="Smart Learning Platform",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Smart Learning Management System")

st.subheader("Learn Smart. Identify Skills. Build Your Career.")

st.write("""
A platform that helps learners identify their skill gaps,
discover relevant courses, and monitor their learning progress
based on their desired career role.
""")

st.divider()

st.subheader("Platform Modules")

col1, col2 = st.columns(2)

with col1:
    st.info("""
    **👤 Learner Management**

    Create and manage learner profiles,
    current skills, and career goals.
    """)

    st.info("""
    **🎯 Skill Gap Analysis**

    Compare existing skills with the
    skills required for a target job role.
    """)

with col2:
    st.info("""
    **📚 Course Recommendations**

    Recommend suitable courses to
    improve missing skills.
    """)

    st.info("""
    **📊 Progress & Reports**

    Monitor course completion,
    assessment scores, and learning progress.
    """)

st.divider()

st.subheader("How the Platform Works")

st.markdown("""
1. Register learner information.
2. Select a desired career role.
3. Analyze missing skills.
4. Receive suitable course recommendations.
5. Track learning progress and assessment results.
""")

st.success("Welcome to your Smart Learning Platform!")
