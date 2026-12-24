import pandas as pd

from database.connection import get_connection


# ==========================================
# 1. GET ALL ENROLLED COURSES FOR A LEARNER
# ==========================================

def get_course_progress(learner_id):
    conn = get_connection()
    if conn is None:
        raise RuntimeError("Database connection failed.")

    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            SELECT
                e.enrollment_id,
                e.learner_id,
                c.course_id,
                c.course_name,
                c.difficulty,
                c.duration_hours,
                e.progress_percent,
                e.status,
                e.enrolled_at,
                e.completed_at
            FROM enrollments e
            JOIN courses c ON e.course_id = c.course_id
            WHERE e.learner_id = %s
            ORDER BY e.enrolled_at DESC, e.enrollment_id DESC
        """

        cursor.execute(query, (learner_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# ==========================================
# 2. UPDATE COURSE PROGRESS (with ownership check)
# ==========================================

def update_course_progress(enrollment_id, progress, learner_id=None):
    try:
        progress_val = int(round(float(progress)))
    except (TypeError, ValueError):
        raise ValueError("Progress must be a number between 0 and 100.")

    if progress_val < 0 or progress_val > 100:
        raise ValueError("Progress must be between 0 and 100.")

    is_completed = progress_val == 100
    status = "Completed" if is_completed else "In Progress"

    conn = get_connection()
    if conn is None:
        raise RuntimeError("Database connection failed.")

    cursor = conn.cursor()

    try:
        if learner_id is not None:
            query = """
                UPDATE enrollments
                SET progress_percent = %s,
                    status = %s,
                    completed_at = CASE WHEN %s = 100 THEN COALESCE(completed_at, CURRENT_TIMESTAMP) ELSE NULL END
                WHERE enrollment_id = %s AND learner_id = %s
            """
            cursor.execute(
                query,
                (progress_val, status, progress_val, enrollment_id, learner_id)
            )
        else:
            query = """
                UPDATE enrollments
                SET progress_percent = %s,
                    status = %s,
                    completed_at = CASE WHEN %s = 100 THEN COALESCE(completed_at, CURRENT_TIMESTAMP) ELSE NULL END
                WHERE enrollment_id = %s
            """
            cursor.execute(query, (progress_val, status, progress_val, enrollment_id))

        if cursor.rowcount == 0:
            # Verify whether the record exists and belongs to the learner
            check_query = (
                "SELECT enrollment_id FROM enrollments WHERE enrollment_id = %s AND learner_id = %s"
                if learner_id is not None
                else "SELECT enrollment_id FROM enrollments WHERE enrollment_id = %s"
            )
            params = (enrollment_id, learner_id) if learner_id is not None else (enrollment_id,)
            cursor.execute(check_query, params)
            if cursor.fetchone() is None:
                raise ValueError("Enrollment record not found or access denied.")

        conn.commit()
        return status

    except Exception:
        if conn.is_connected():
            conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# ==========================================
# 3. ADD ASSESSMENT SCORE (with ownership check)
# ==========================================

def add_assessment_score(
    enrollment_id,
    score,
    max_score,
    learner_id=None,
    assessment_title="Course Assessment",
):
    try:
        score_val = float(score)
        max_score_val = float(max_score)
    except (TypeError, ValueError):
        raise ValueError("Score and maximum score must be numeric values.")

    if max_score_val <= 0:
        raise ValueError("Maximum score must be greater than 0.")

    if score_val < 0 or score_val > max_score_val:
        raise ValueError("Score must be between 0 and the maximum score.")

    title = (assessment_title or "Course Assessment").strip()[:150] or "Course Assessment"

    conn = get_connection()
    if conn is None:
        raise RuntimeError("Database connection failed.")

    cursor = conn.cursor()

    try:
        # Enforce ownership so a learner can only record scores on their own enrollments
        if learner_id is not None:
            cursor.execute(
                "SELECT enrollment_id FROM enrollments WHERE enrollment_id = %s AND learner_id = %s",
                (enrollment_id, learner_id)
            )
            if cursor.fetchone() is None:
                raise ValueError("Enrollment record not found or access denied.")

        query = """
            INSERT INTO assessments
            (enrollment_id, assessment_title, score, max_score)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (enrollment_id, title, score_val, max_score_val))
        conn.commit()

    except Exception:
        if conn.is_connected():
            conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# ==========================================
# 4. GET ASSESSMENT HISTORY
# ==========================================

def get_assessment_history(learner_id):
    conn = get_connection()
    if conn is None:
        raise RuntimeError("Database connection failed.")

    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            SELECT
                a.assessment_id,
                a.enrollment_id,
                c.course_id,
                c.course_name,
                a.assessment_title,
                CAST(a.score AS DOUBLE) AS score,
                CAST(a.max_score AS DOUBLE) AS max_score,
                ROUND((a.score / a.max_score) * 100, 2) AS percentage,
                a.assessed_at
            FROM assessments a
            JOIN enrollments e ON a.enrollment_id = e.enrollment_id
            JOIN courses c ON e.course_id = c.course_id
            WHERE e.learner_id = %s
            ORDER BY a.assessed_at DESC, a.assessment_id DESC
        """

        cursor.execute(query, (learner_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# ==========================================
# 5. CALCULATE PROGRESS SUMMARY
# ==========================================

def get_progress_summary(learner_id):
    courses = get_course_progress(learner_id)
    assessments = get_assessment_history(learner_id)

    total_courses = len(courses)
    completed_courses = sum(
        1 for course in courses
        if course["status"] == "Completed"
    )
    ongoing_courses = total_courses - completed_courses

    average_progress = (
        sum(course["progress_percent"] for course in courses) / total_courses
        if total_courses > 0 else 0.0
    )

    total_assessments = len(assessments)
    average_score = (
        sum(float(a["percentage"]) for a in assessments) / total_assessments
        if total_assessments > 0 else 0.0
    )

    return {
        "total_courses": total_courses,
        "completed_courses": completed_courses,
        "ongoing_courses": ongoing_courses,
        "average_progress": round(average_progress, 2),
        "total_assessments": total_assessments,
        "average_score": round(average_score, 2),
    }


# ==========================================
# 6. BUILD EXPORTABLE PROGRESS REPORT CSV
# ==========================================

def build_progress_report_df(learner_id):
    """Return a DataFrame combining enrolled courses with latest assessment summary."""
    courses = get_course_progress(learner_id)
    assessments = get_assessment_history(learner_id)

    if not courses:
        return pd.DataFrame(columns=[
            "Course Name",
            "Difficulty",
            "Duration (Hours)",
            "Progress (%)",
            "Status",
            "Assessments Taken",
            "Average Assessment (%)",
            "Enrolled At",
            "Completed At",
        ])

    scores_by_enrollment = {}
    for record in assessments:
        eid = record["enrollment_id"]
        scores_by_enrollment.setdefault(eid, []).append(float(record["percentage"]))

    rows = []
    for course in courses:
        eid = course["enrollment_id"]
        pcts = scores_by_enrollment.get(eid, [])
        avg_pct = round(sum(pcts) / len(pcts), 2) if pcts else None
        rows.append({
            "Course Name": course["course_name"],
            "Difficulty": course["difficulty"],
            "Duration (Hours)": course["duration_hours"],
            "Progress (%)": course["progress_percent"],
            "Status": course["status"],
            "Assessments Taken": len(pcts),
            "Average Assessment (%)": avg_pct,
            "Enrolled At": course["enrolled_at"],
            "Completed At": course["completed_at"] or "",
        })

    return pd.DataFrame(rows)
