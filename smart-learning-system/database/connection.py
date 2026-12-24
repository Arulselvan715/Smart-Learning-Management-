import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

# Load environment variables from the project root .env file (if present)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

_last_error = None


def get_db_config():
    """Return MySQL connection settings from environment variables."""
    port_raw = os.getenv("DB_PORT", "3306")
    try:
        port = int(port_raw)
    except ValueError:
        port = 3306

    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": port,
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "smart_learning"),
        "connection_timeout": 5,
    }


def get_last_error():
    """Return the most recent database connection error message, if any."""
    return _last_error


def get_connection():
    """Create and return a MySQL connection, or None if connection fails."""
    global _last_error
    config = get_db_config()

    try:
        connection = mysql.connector.connect(**config)
        if connection.is_connected():
            _last_error = None
            return connection
        _last_error = "MySQL returned an inactive connection."
        return None
    except Error as error:
        _last_error = str(error)
        return None


def test_connection():
    """Verify database connectivity and return (ok, message)."""
    connection = get_connection()
    if connection is None:
        detail = _last_error or "Unknown connection error."
        return False, f"Database connection failed: {detail}"

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        return True, "Connected to MySQL successfully."
    except Error as error:
        return False, f"Database health check failed: {error}"
    finally:
        if connection.is_connected():
            connection.close()


def init_database(schema_path=None):
    """Initialize database schema and seed data from database/schema.sql."""
    path = Path(schema_path) if schema_path else (_PROJECT_ROOT / "database" / "schema.sql")
    if not path.exists():
        return False, f"Schema file not found: {path}"

    config = get_db_config()
    config_without_db = {k: v for k, v in config.items() if k != "database"}

    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**config_without_db)
        cursor = connection.cursor()
        sql_script = path.read_text(encoding="utf-8")

        for statement in _split_sql_statements(sql_script):
            cursor.execute(statement)

        connection.commit()
        return True, "Database initialized successfully."
    except Error as error:
        if connection and connection.is_connected():
            connection.rollback()
        return False, f"Database initialization failed: {error}"
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


def _split_sql_statements(sql_script):
    """Split a SQL script into individual statements, ignoring comments."""
    statements = []
    current = []

    for line in sql_script.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            statement = "\n".join(current).strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            current = []

    leftover = "\n".join(current).strip().rstrip(";").strip()
    if leftover:
        statements.append(leftover)

    return statements
