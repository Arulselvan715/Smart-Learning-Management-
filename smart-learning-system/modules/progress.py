
from database.connection import get_connection


def get_course_progress(learner_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT
            e.id AS enrollment_id,
            e.learner_id,
            c.id AS course_id,
            c.course_name,
            e.progress_percent,
            e.status
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        WHERE e.learner_id = %s
    """

    cursor.execute(query, (learner_id,))
    result = cursor.fetchall()

    cursor.close()
    conn.close()

    return result


def update_course_progress(enrollment_id, progress):
    if progress < 0 or progress > 100:
        raise ValueError("Progress must be between 0 and 100")

    status = "Completed" if progress == 100 else "In Progress"

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        UPDATE enrollments
        SET progress_percent = %s,
            status = %s
        WHERE id = %s
    """

    cursor.execute(query, (progress, status, enrollment_id))

    conn.commit()
    cursor.close()
    conn.close()


def add_assessment_score(enrollment_id, score, max_score):
    if max_score <= 0 or score < 0 or score > max_score:
        raise ValueError("Invalid assessment score")

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        INSERT INTO assessments
        (enrollment_id, score, max_score)
        VALUES (%s, %s, %s)
    """

    cursor.execute(query, (enrollment_id, score, max_score))

    conn.commit()
    cursor.close()
    conn.close()


def get_assessment_history(learner_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT
            c.course_name,
            a.score,
            a.max_score,
            a.assessed_at
        FROM assessments a
        JOIN enrollments e ON a.enrollment_id = e.id
        JOIN courses c ON e.course_id = c.id
        WHERE e.learner_id = %s
        ORDER BY a.assessed_at DESC
    """

    cursor.execute(query, (learner_id,))
    result = cursor.fetchall()

    cursor.close()
    conn.close()

    return result


def get_progress_summary(learner_id):
    courses = get_course_progress(learner_id)

    total = len(courses)
    completed = sum(
        1 for course in courses
        if course["status"] == "Completed"
    )

    average_progress = (
        sum(course["progress_percent"] for course in courses) / total
        if total > 0 else 0
    )

    return {
        "total_courses": total,
        "completed_courses": completed,
        "average_progress": round(average_progress, 2)
    }
