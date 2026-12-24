from database.connection import get_connection


def _normalize_course_row(row):
    """Normalize a DB course row to expose both canonical and legacy keys."""
    duration = int(row["duration_hours"])
    skill_label = row.get("skill_names") or row.get("skill_name") or "General"
    skills_list = [s.strip() for s in skill_label.split(",") if s.strip()]

    return {
        "course_id": row["course_id"],
        "id": row["course_id"],
        "course_name": row["course_name"],
        "name": row["course_name"],
        "description": row["description"],
        "difficulty": row["difficulty"],
        "duration_hours": duration,
        "duration": duration,
        "skill": skill_label,
        "skills": skills_list,
    }


# ==========================================
# COURSE CATALOGUE (MySQL-backed)
# ==========================================

def get_all_courses():
    """Fetch the complete course catalogue mapped to skills from MySQL."""
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT
                c.course_id,
                c.course_name,
                c.description,
                c.difficulty,
                c.duration_hours,
                GROUP_CONCAT(s.skill_name ORDER BY s.skill_name SEPARATOR ', ') AS skill_names
            FROM courses c
            LEFT JOIN course_skills cs ON c.course_id = cs.course_id
            LEFT JOIN skills s ON cs.skill_id = s.skill_id
            GROUP BY c.course_id, c.course_name, c.description, c.difficulty, c.duration_hours
            ORDER BY c.course_name
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        return [_normalize_course_row(row) for row in rows]
    except Exception:
        return []
    finally:
        cursor.close()
        connection.close()


# ==========================================
# RECOMMENDATIONS (MySQL-backed)
# ==========================================

def recommend_courses(missing_skills, learner_id=None):
    """Recommend courses mapped to the learner's missing skills."""
    cleaned = []
    seen = set()
    for skill in missing_skills or []:
        if skill and skill.strip():
            key = skill.strip().lower()
            if key not in seen:
                seen.add(key)
                cleaned.append(key)

    if not cleaned:
        return []

    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        placeholders = ", ".join(["%s"] * len(cleaned))
        query = f"""
            SELECT
                c.course_id,
                c.course_name,
                c.description,
                c.difficulty,
                c.duration_hours,
                GROUP_CONCAT(DISTINCT s.skill_name ORDER BY s.skill_name SEPARATOR ', ') AS skill_names
            FROM courses c
            JOIN course_skills cs ON c.course_id = cs.course_id
            JOIN skills s ON cs.skill_id = s.skill_id
            WHERE LOWER(s.skill_name) IN ({placeholders})
            GROUP BY c.course_id, c.course_name, c.description, c.difficulty, c.duration_hours
            ORDER BY
                FIELD(c.difficulty, 'Beginner', 'Intermediate', 'Advanced'),
                c.duration_hours ASC,
                c.course_name ASC
        """
        cursor.execute(query, tuple(cleaned))
        courses = [_normalize_course_row(row) for row in cursor.fetchall()]

        if learner_id is not None:
            enrolled_map = get_learner_enrollment_status_map(learner_id)
            for course in courses:
                course["enrollment_status"] = enrolled_map.get(course["course_id"])

        return courses
    except Exception:
        return []
    finally:
        cursor.close()
        connection.close()


# ==========================================
# ENROLLMENT MANAGEMENT
# ==========================================

def get_learner_enrollment_status_map(learner_id):
    """Return {course_id: status} for all courses a learner is enrolled in."""
    connection = get_connection()
    if connection is None:
        return {}

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT course_id, status
            FROM enrollments
            WHERE learner_id = %s
            """,
            (learner_id,)
        )
        return {row["course_id"]: row["status"] for row in cursor.fetchall()}
    except Exception:
        return {}
    finally:
        cursor.close()
        connection.close()


def get_enrolled_course_ids(learner_id):
    """Return set of course_ids already enrolled by the learner."""
    return set(get_learner_enrollment_status_map(learner_id).keys())


def enroll_in_course(learner_id, course_id):
    """Enroll a learner in a course while preventing duplicate enrollments."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor(dictionary=True)
    try:
        # Verify course exists
        cursor.execute(
            "SELECT course_id, course_name FROM courses WHERE course_id = %s",
            (course_id,)
        )
        course = cursor.fetchone()
        if course is None:
            return False, "Selected course was not found."

        # Check for existing enrollment (prevents duplicate active enrollments)
        cursor.execute(
            """
            SELECT enrollment_id, status
            FROM enrollments
            WHERE learner_id = %s AND course_id = %s
            """,
            (learner_id, course_id)
        )
        existing = cursor.fetchone()
        if existing is not None:
            if existing["status"] == "Completed":
                return False, f"You have already completed '{course['course_name']}'."
            return False, f"You are already enrolled in '{course['course_name']}'."

        cursor.execute(
            """
            INSERT INTO enrollments (learner_id, course_id, progress_percent, status)
            VALUES (%s, %s, 0, 'In Progress')
            """,
            (learner_id, course_id)
        )
        connection.commit()
        return True, f"Successfully enrolled in '{course['course_name']}'!"

    except Exception as error:
        if connection.is_connected():
            connection.rollback()
        if getattr(error, "errno", None) == 1062:
            return False, "You are already enrolled in this course."
        return False, f"Enrollment failed: {error}"
    finally:
        cursor.close()
        connection.close()


# ==========================================
# FILTERING & LEARNING PATH HELPERS
# ==========================================

def filter_courses(course_list, difficulty):
    """Filter a list of course dicts by difficulty level."""
    if not difficulty or difficulty == "All":
        return list(course_list)

    return [
        course for course in course_list
        if course.get("difficulty") == difficulty
    ]


def generate_learning_path(recommended_courses):
    """Sort recommended courses from Beginner -> Advanced and shortest first."""
    difficulty_order = {
        "Beginner": 1,
        "Intermediate": 2,
        "Advanced": 3,
    }

    return sorted(
        recommended_courses,
        key=lambda course: (
            difficulty_order.get(course.get("difficulty"), 99),
            course.get("duration_hours", course.get("duration", 0)),
        )
    )


def calculate_total_duration(course_list):
    """Calculate total duration in hours across the given course list."""
    return sum(
        course.get("duration_hours", course.get("duration", 0))
        for course in course_list
    )
