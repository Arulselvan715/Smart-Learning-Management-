
import hashlib
import hmac
import secrets

from database.connection import get_connection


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

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        full_name = full_name.strip()
        email = email.strip().lower()

        if not full_name or not email or not password:
            return False, "All fields are required."

        if len(password) < 8:
            return False, "Password must contain at least 8 characters."

        password_hash = hash_password(password)

        query = """
            INSERT INTO learners
            (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """

        cursor.execute(
            query,
            (full_name, email, password_hash)
        )

        connection.commit()

        return True, "Registration successful! Please log in."

    except Exception as error:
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

    connection = get_connection()

    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT learner_id, full_name, email, password_hash
            FROM learners
            WHERE email = %s
        """

        cursor.execute(query, (email.strip().lower(),))
        learner = cursor.fetchone()

        if learner and verify_password(
            password,
            learner["password_hash"]
        ):
            return {
                "learner_id": learner["learner_id"],
                "full_name": learner["full_name"],
                "email": learner["email"]
            }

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
                l.target_role_id,
                j.role_name
            FROM learners l
            LEFT JOIN job_roles j
                ON l.target_role_id = j.role_id
            WHERE l.learner_id = %s
        """

        cursor.execute(query, (learner_id,))

        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


# ==========================================
# UPDATE LEARNER PROFILE
# ==========================================

def update_learner_profile(learner_id, full_name, target_role_id):

    connection = get_connection()

    if connection is None:
        return False

    cursor = connection.cursor()

    try:
        query = """
            UPDATE learners
            SET full_name = %s,
                target_role_id = %s
            WHERE learner_id = %s
        """

        cursor.execute(
            query,
            (full_name.strip(), target_role_id, learner_id)
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        return False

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
            "SELECT role_id, role_name FROM job_roles ORDER BY role_name"
        )

        return cursor.fetchall()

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
            "SELECT skill_id, skill_name FROM skills ORDER BY skill_name"
        )

        return cursor.fetchall()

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
                ls.proficiency_level
            FROM learner_skills ls
            JOIN skills s
                ON ls.skill_id = s.skill_id
            WHERE ls.learner_id = %s
            ORDER BY s.skill_name
        """

        cursor.execute(query, (learner_id,))

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


# ==========================================
# ADD LEARNER SKILL
# ==========================================

def add_learner_skill(learner_id, skill_name, proficiency_level):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        skill_name = skill_name.strip()

        if not skill_name:
            return False, "Enter a skill name."

        # Find existing skill or create a new one
        cursor.execute(
            "INSERT IGNORE INTO skills (skill_name) VALUES (%s)",
            (skill_name,)
        )

        cursor.execute(
            "SELECT skill_id FROM skills WHERE skill_name = %s",
            (skill_name,)
        )

        result = cursor.fetchone()

        if result is None:
            return False, "Could not find or create skill."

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
        connection.rollback()
        return False

    finally:
        cursor.close()
        connection.close()
