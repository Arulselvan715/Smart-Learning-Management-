
# Course Database

courses = [
    {
        "id": 1,
        "name": "Statistics for Beginners",
        "skill": "Statistics",
        "difficulty": "Beginner",
        "duration": 5,
        "description": "Learn basic statistics, mean, median, mode and probability."
    },
    {
        "id": 2,
        "name": "Advanced Statistics",
        "skill": "Statistics",
        "difficulty": "Advanced",
        "duration": 10,
        "description": "Learn advanced statistical methods and data analysis."
    },
    {
        "id": 3,
        "name": "Power BI Fundamentals",
        "skill": "Power BI",
        "difficulty": "Beginner",
        "duration": 8,
        "description": "Learn dashboards, reports and data visualization."
    },
    {
        "id": 4,
        "name": "Advanced Power BI",
        "skill": "Power BI",
        "difficulty": "Advanced",
        "duration": 12,
        "description": "Learn advanced DAX, data modeling and reporting."
    },
    {
        "id": 5,
        "name": "Python Programming",
        "skill": "Python",
        "difficulty": "Beginner",
        "duration": 10,
        "description": "Learn Python programming from the basics."
    },
    {
        "id": 6,
        "name": "Advanced Python",
        "skill": "Python",
        "difficulty": "Advanced",
        "duration": 15,
        "description": "Learn advanced Python programming."
    },
    {
        "id": 7,
        "name": "SQL Fundamentals",
        "skill": "SQL",
        "difficulty": "Beginner",
        "duration": 6,
        "description": "Learn SQL queries and database operations."
    },
    {
        "id": 8,
        "name": "Machine Learning Basics",
        "skill": "Machine Learning",
        "difficulty": "Intermediate",
        "duration": 12,
        "description": "Understand machine learning algorithms."
    },
    {
        "id": 9,
        "name": "Data Visualization",
        "skill": "Data Visualization",
        "difficulty": "Intermediate",
        "duration": 7,
        "description": "Learn how to visualize and present data."
    },
    {
        "id": 10,
        "name": "Excel for Data Analysis",
        "skill": "Excel",
        "difficulty": "Beginner",
        "duration": 5,
        "description": "Learn Excel functions and data analysis."
    }
]


# Get all available courses

def get_all_courses():
    return courses


# Recommend courses based on missing skills

def recommend_courses(missing_skills):

    recommended = []

    for skill in missing_skills:

        for course in courses:

            if course["skill"].lower() == skill.lower():

                recommended.append(course)

    return recommended


# Filter courses based on difficulty

def filter_courses(course_list, difficulty):

    if difficulty == "All":
        return course_list

    filtered = []

    for course in course_list:

        if course["difficulty"] == difficulty:
            filtered.append(course)

    return filtered


# Generate personalized learning path

def generate_learning_path(recommended_courses):

    difficulty_order = {
        "Beginner": 1,
        "Intermediate": 2,
        "Advanced": 3
    }

    learning_path = sorted(
        recommended_courses,
        key=lambda course: (
            difficulty_order[course["difficulty"]],
            course["duration"]
        )
    )

    return learning_path


# Calculate total learning duration

def calculate_total_duration(course_list):

    total = 0

    for course in course_list:
        total += course["duration"]

    return total
