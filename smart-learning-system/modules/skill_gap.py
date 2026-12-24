from database.connection import get_connection


# ==========================================
# CORE SKILL GAP CALCULATION (Pure Functions)
# ==========================================

def get_missing_skills(current_skills, required_skills):
    """Return required skills missing from current_skills (preserving display casing)."""
    current_normalized = {
        skill.strip().lower()
        for skill in current_skills
        if skill and skill.strip()
    }

    missing_skills = []
    seen = set()

    for skill in required_skills:
        cleaned = skill.strip() if skill else ""
        key = cleaned.lower()
        if cleaned and key not in seen and key not in current_normalized:
            seen.add(key)
            missing_skills.append(cleaned)

    return missing_skills


def calculate_skill_gap(current_skills, required_skills):
    """Compare current skills against required skills and return gap metrics."""
    current_normalized = {
        skill.strip().lower()
        for skill in current_skills
        if skill and skill.strip()
    }

    unique_required = []
    seen = set()
    for skill in required_skills:
        cleaned = skill.strip() if skill else ""
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            unique_required.append(cleaned)

    matched_skill_names = [
        skill for skill in unique_required
        if skill.lower() in current_normalized
    ]
    missing_skills = get_missing_skills(current_skills, unique_required)

    total_skills = len(unique_required)
    matched_count = len(matched_skill_names)

    if total_skills == 0:
        percentage = 0.0
    else:
        percentage = (matched_count / total_skills) * 100

    return {
        "current_skills": list(current_skills),
        "required_skills": unique_required,
        "matched_skills_list": matched_skill_names,
        "missing_skills": missing_skills,
        "matched_skills": matched_count,
        "total_skills": total_skills,
        "completion_percentage": round(percentage, 2),
    }


# ==========================================
# DATABASE-BACKED JOB ROLE & SKILL QUERIES
# ==========================================

def get_all_job_roles():
    """Fetch all predefined job roles from MySQL."""
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT role_id, role_name, description
            FROM job_roles
            ORDER BY role_name
            """
        )
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        cursor.close()
        connection.close()


def get_required_skills_for_role(role_id):
    """Fetch required skill records for a specific job role."""
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT s.skill_id, s.skill_name, s.category, rs.importance
            FROM role_skills rs
            JOIN skills s ON rs.skill_id = s.skill_id
            WHERE rs.role_id = %s
            ORDER BY rs.importance, s.skill_name
        """
        cursor.execute(query, (role_id,))
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        cursor.close()
        connection.close()


def analyze_learner_skill_gap(learner_id, role_id=None):
    """Run full database-backed skill gap analysis for the logged-in learner.

    Uses the learner's saved target_role_id when role_id is not explicitly passed.
    """
    connection = get_connection()
    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)
    try:
        # Resolve learner and role
        cursor.execute(
            """
            SELECT learner_id, full_name, target_role_id
            FROM learners
            WHERE learner_id = %s
            """,
            (learner_id,)
        )
        learner = cursor.fetchone()
        if learner is None:
            return None

        effective_role_id = role_id if role_id is not None else learner["target_role_id"]
        if effective_role_id is None:
            return {
                "learner_id": learner_id,
                "role_id": None,
                "role_name": None,
                "current_skills": [],
                "required_skills": [],
                "matched_skills_list": [],
                "missing_skills": [],
                "matched_skills": 0,
                "total_skills": 0,
                "completion_percentage": 0.0,
            }

        cursor.execute(
            "SELECT role_id, role_name, description FROM job_roles WHERE role_id = %s",
            (effective_role_id,)
        )
        role = cursor.fetchone()
        if role is None:
            return None

        # Fetch learner's current skills
        cursor.execute(
            """
            SELECT s.skill_name, ls.proficiency_level
            FROM learner_skills ls
            JOIN skills s ON ls.skill_id = s.skill_id
            WHERE ls.learner_id = %s
            ORDER BY s.skill_name
            """,
            (learner_id,)
        )
        learner_skill_rows = cursor.fetchall()
        current_skill_names = [row["skill_name"] for row in learner_skill_rows]
        proficiency_map = {
            row["skill_name"].lower(): row["proficiency_level"]
            for row in learner_skill_rows
        }

        # Fetch role's required skills
        cursor.execute(
            """
            SELECT s.skill_name, rs.importance
            FROM role_skills rs
            JOIN skills s ON rs.skill_id = s.skill_id
            WHERE rs.role_id = %s
            ORDER BY rs.importance, s.skill_name
            """,
            (effective_role_id,)
        )
        required_rows = cursor.fetchall()
        required_skill_names = [row["skill_name"] for row in required_rows]

        gap = calculate_skill_gap(current_skill_names, required_skill_names)
        gap["learner_id"] = learner_id
        gap["role_id"] = role["role_id"]
        gap["role_name"] = role["role_name"]
        gap["role_description"] = role["description"]
        gap["proficiency_map"] = proficiency_map
        return gap

    except Exception:
        return None
    finally:
        cursor.close()
        connection.close()
