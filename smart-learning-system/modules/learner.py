import hashlib
import hmac
import re
import secrets

from database.connection import get_connection, get_last_error

VALID_PROFICIENCY_LEVELS = ("Beginner", "Intermediate", "Advanced")
VALID_EXPERIENCE_LEVELS = ("Beginner", "Intermediate", "Advanced")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ==========================================
# VALIDATION HELPERS
# ==========================================

def is_valid_email(email):
    if not isinstance(email, str):
        return False
    return bool(_EMAIL_PATTERN.match(email.strip()))


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            600000
        ).hex()

        return hmac.compare_digest(new_hash, original_hash)

    except (ValueError, AttributeError):
        return False


# ==========================================
# LEARNER REGISTRATION
# ==========================================

def register_learner(full_name, email, password):
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if not full_name or not email or not password:
        return False, "All fields are required."

    if len(full_name) > 150:
        return False, "Full name must be 150 characters or fewer."

    if not is_valid_email(email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    connection = get_connection()
    if connection is None:
        detail = get_last_error()
        return False, f"Database connection failed. {detail or ''}".strip()

    cursor = connection.cursor()

    try:
        password_hash = hash_password(password)

        query = """
            INSERT INTO learners
            (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """

        cursor.execute(query, (full_name, email, password_hash))
        connection.commit()

        return True, "Registration successful! Please log in."

    except Exception as error:
        if connection.is_connected():
            connection.rollback()

        if getattr(error, "errno", None) == 1062:
            return False, "This email is already registered."

        return False, f"Registration failed: {error}"

    finally:
        cursor.close()
        connection.close()


# ==========================================
# LEARNER LOGIN
# ==========================================

def authenticate_learner(email, password):
    email = (email or "").strip().lower()
    password = password or ""

    if not email or not password:
        return None

    connection = get_connection()
    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT learner_id, full_name, email, password_hash, target_role_id
            FROM learners
            WHERE email = %s
        """

        cursor.execute(query, (email,))
        learner = cursor.fetchone()

        if learner and verify_password(password, learner["password_hash"]):
            return {
                "learner_id": learner["learner_id"],
                "full_name": learner["full_name"],
                "email": learner["email"],
                "target_role_id": learner["target_role_id"],
            }

        return None

    except Exception:
        return None

    finally:
        cursor.close()
        connection.close()


# ==========================================
# GET LEARNER PROFILE
# ==========================================

def get_learner_profile(learner_id):
    connection = get_connection()
    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT
                l.learner_id,
                l.full_name,
                l.email,
                l.bio,
                l.experience_level,
                l.target_role_id,
                l.created_at,
                j.role_name,
                j.description AS role_description
            FROM learners l
            LEFT JOIN job_roles j
                ON l.target_role_id = j.role_id
            WHERE l.learner_id = %s
        """

        cursor.execute(query, (learner_id,))
        return cursor.fetchone()

    except Exception:
        return None

    finally:
        cursor.close()
        connection.close()


# ==========================================
# UPDATE LEARNER PROFILE
# ==========================================

def update_learner_profile(
    learner_id,
    full_name,
    target_role_id,
    bio=None,
    experience_level=None,
):
    full_name = (full_name or "").strip()
    if not full_name or len(full_name) > 150:
        return False

    if experience_level is not None and experience_level not in VALID_EXPERIENCE_LEVELS:
        return False

    connection = get_connection()
    if connection is None:
        return False

    cursor = connection.cursor()

    try:
        fields = ["full_name = %s", "target_role_id = %s"]
        params = [full_name, target_role_id]

        if bio is not None:
            fields.append("bio = %s")
            params.append(bio.strip()[:1000] if bio.strip() else None)

        if experience_level is not None:
            fields.append("experience_level = %s")
            params.append(experience_level)

        params.append(learner_id)
        query = f"""
            UPDATE learners
            SET {", ".join(fields)}
            WHERE learner_id = %s
        """

        cursor.execute(query, tuple(params))
        connection.commit()

        # Verify the learner row exists (rowcount can be 0 if values were unchanged)
        cursor.execute(
            "SELECT learner_id FROM learners WHERE learner_id = %s",
            (learner_id,)
        )
        return cursor.fetchone() is not None

    except Exception:
        if connection.is_connected():
            connection.rollback()
        return False

    finally:
        cursor.close()
        connection.close()


def update_target_role(learner_id, target_role_id):
    """Update only the learner's target job role."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        if target_role_id is not None:
            cursor.execute(
                "SELECT role_id FROM job_roles WHERE role_id = %s",
                (target_role_id,)
            )
            if cursor.fetchone() is None:
                return False, "Selected job role does not exist."

        cursor.execute(
            """
            UPDATE learners
            SET target_role_id = %s
            WHERE learner_id = %s
            """,
            (target_role_id, learner_id)
        )
        connection.commit()
        return True, "Target job role updated successfully."

    except Exception as error:
        if connection.is_connected():
            connection.rollback()
        return False, f"Unable to update target role: {error}"

    finally:
        cursor.close()
        connection.close()


# ==========================================
# GET AVAILABLE JOB ROLES
# ==========================================

def get_job_roles():
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT role_id, role_name, description FROM job_roles ORDER BY role_name"
        )
        return cursor.fetchall()

    except Exception:
        return []

    finally:
        cursor.close()
        connection.close()


# ==========================================
# GET AVAILABLE SKILLS
# ==========================================

def get_available_skills():
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT skill_id, skill_name, category FROM skills ORDER BY skill_name"
        )
        return cursor.fetchall()

    except Exception:
        return []

    finally:
        cursor.close()
        connection.close()


# ==========================================
# GET LEARNER SKILLS
# ==========================================

def get_learner_skills(learner_id):
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT
                s.skill_id,
                s.skill_name,
                s.category,
                ls.proficiency_level
            FROM learner_skills ls
            JOIN skills s
                ON ls.skill_id = s.skill_id
            WHERE ls.learner_id = %s
            ORDER BY s.skill_name
        """

        cursor.execute(query, (learner_id,))
        return cursor.fetchall()

    except Exception:
        return []

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADD LEARNER SKILL
# ==========================================

def add_learner_skill(learner_id, skill_name, proficiency_level):
    skill_name = (skill_name or "").strip()

    if not skill_name:
        return False, "Enter a skill name."

    if len(skill_name) > 100:
        return False, "Skill name must be 100 characters or fewer."

    if proficiency_level not in VALID_PROFICIENCY_LEVELS:
        return False, "Select a valid proficiency level."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        # Case-insensitive lookup first to reuse canonical skill casing
        cursor.execute(
            "SELECT skill_id FROM skills WHERE LOWER(skill_name) = LOWER(%s)",
            (skill_name,)
        )
        result = cursor.fetchone()

        if result is None:
            cursor.execute(
                "INSERT INTO skills (skill_name) VALUES (%s)",
                (skill_name,)
            )
            skill_id = cursor.lastrowid
        else:
            skill_id = result[0]

        cursor.execute(
            """
            INSERT INTO learner_skills
            (learner_id, skill_id, proficiency_level)
            VALUES (%s, %s, %s)
            """,
            (learner_id, skill_id, proficiency_level)
        )

        connection.commit()
        return True, "Skill added successfully."

    except Exception as error:
        if connection.is_connected():
            connection.rollback()

        if getattr(error, "errno", None) == 1062:
            return False, "You already added this skill."

        return False, f"Unable to add skill: {error}"

    finally:
        cursor.close()
        connection.close()


# ==========================================
# UPDATE SKILL PROFICIENCY
# ==========================================

def update_skill_level(learner_id, skill_id, proficiency_level):
    if proficiency_level not in VALID_PROFICIENCY_LEVELS:
        return False

    connection = get_connection()
    if connection is None:
        return False

    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            UPDATE learner_skills
            SET proficiency_level = %s
            WHERE learner_id = %s AND skill_id = %s
            """,
            (proficiency_level, learner_id, skill_id)
        )

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        if connection.is_connected():
            connection.rollback()
        return False

    finally:
        cursor.close()
        connection.close()


# ==========================================
# REMOVE LEARNER SKILL
# ==========================================

def remove_learner_skill(learner_id, skill_id):
    connection = get_connection()
    if connection is None:
        return False

    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            DELETE FROM learner_skills
            WHERE learner_id = %s AND skill_id = %s
            """,
            (learner_id, skill_id)
        )

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        if connection.is_connected():
            connection.rollback()
        return False

    finally:
        cursor.close()
        connection.close()
