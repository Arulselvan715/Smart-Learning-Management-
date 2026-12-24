# Smart Learning Management & Skill Recommendation Platform

An integrated Python + Streamlit + MySQL application that helps learners manage their profile and skills, identify skill gaps against target career roles, discover and enroll in recommended courses, track progress and assessment scores, visualize performance with Plotly, and export CSV reports.

## Technology Stack

- **Python** (3.11+)
- **Streamlit** (multi-page app with `st.navigation` and session-based authentication)
- **MySQL** (8.0)
- **Pandas** (tabular reporting & CSV export)
- **Plotly** (interactive progress, readiness, and assessment charts)
- **Docker / Docker Compose**

## Project Structure

```text
smart-learning-system/
├── app.py                        # Main Streamlit entry point & navigation
├── pages/
│   ├── 1_Learner_Profile.py      # Module 1: Profile, skills, target role
│   ├── 2_Skill_Gap.py            # Module 2: Skill gap analysis & Plotly chart
│   ├── 3_Recommendations.py      # Module 3: Recommendations & enrollment
│   └── 4_Progress_Reports.py     # Module 4: Progress, assessments, charts, CSV
├── modules/
│   ├── auth_ui.py                # Shared auth forms, sidebar & session guard
│   ├── learner.py                # Learner auth, profile & skills DB layer
│   ├── skill_gap.py              # Skill gap engine & role queries
│   ├── recommendation.py         # Course catalogue, recommender & enrollment
│   └── progress.py               # Progress tracking, assessments & reports
├── database/
│   ├── connection.py             # Env-based MySQL connector & schema init helper
│   └── schema.sql                # Schema + idempotent sample roles/skills/courses
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start with Docker (Recommended)

1. Navigate into the project directory:
   ```bash
   cd smart-learning-system
   ```

2. Copy `.env.example` to `.env` (optional — defaults work out of the box):
   ```bash
   cp .env.example .env
   ```

3. Build and start MySQL + Streamlit:
   ```bash
   docker compose up --build
   ```

4. Open the application in your browser:
   ```
   http://localhost:8501
   ```

MySQL automatically runs `database/schema.sql` on first startup and persists all data in the `mysql_data` Docker volume.

To stop the services:
```bash
docker compose down
```

To stop and reset the database volume completely:
```bash
docker compose down -v
```

## Local Setup (Without Docker)

1. **Install MySQL 8+** and ensure the server is running.

2. **Install Python dependencies:**
   ```bash
   cd smart-learning-system
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your local MySQL credentials:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   DB_NAME=smart_learning
   ```

4. **Initialize the database schema and sample data:**
   Option A — using the MySQL CLI:
   ```bash
   mysql -u root -p < database/schema.sql
   ```
   Option B — using Python:
   ```bash
   python -c "from database.connection import init_database; print(init_database())"
   ```

5. **Run the Streamlit application:**
   ```bash
   streamlit run app.py
   ```

## Database Schema Summary

All tables use consistent `*_id` primary keys and foreign keys with `utf8mb4_unicode_ci` collation:

- `job_roles` (`role_id`, `role_name`, `description`)
- `skills` (`skill_id`, `skill_name`, `category`)
- `learners` (`learner_id`, `full_name`, `email`, `password_hash`, `bio`, `experience_level`, `target_role_id`)
- `learner_skills` (`learner_id`, `skill_id`, `proficiency_level`)
- `role_skills` (`role_id`, `skill_id`, `importance`)
- `courses` (`course_id`, `course_name`, `description`, `difficulty`, `duration_hours`)
- `course_skills` (`course_id`, `skill_id`)
- `enrollments` (`enrollment_id`, `learner_id`, `course_id`, `progress_percent`, `status`, `enrolled_at`, `completed_at`) — `UNIQUE (learner_id, course_id)` prevents duplicate enrollments
- `assessments` (`assessment_id`, `enrollment_id`, `assessment_title`, `score`, `max_score`, `assessed_at`)

Seed data includes 5 job roles (`Data Analyst`, `Python Developer`, `Cybersecurity Analyst`, `Web Developer`, `Machine Learning Engineer`), 18 skills, and 21 courses mapped to every required role skill.

## End-to-End Workflow

1. **Register & Login** on the Home page (or any module page).
2. **Learner Profile**: complete bio, experience level, add/edit/delete skills, and choose a target job role.
3. **Skill Gap Analysis**: review matched skills, missing skills, skill match percentage, and readiness donut chart.
4. **Course Recommendations**: view courses mapped to missing skills, filter by difficulty, view your ordered learning path, and click **Enroll Now**.
5. **Progress & Reports**: update course progress (100% automatically marks `Completed`), record assessment scores, view Plotly charts, and download CSV reports.

## Security & Validation

- Passwords are salted and hashed with `PBKDF2-HMAC-SHA256` (600,000 iterations) and verified with `hmac.compare_digest`.
- All SQL queries use parameterized placeholders (`%s`).
- Profile, skill, progress, and assessment operations are scoped to the logged-in `learner_id` with ownership checks in the backend queries.
- Inputs (email format, password length, proficiency levels, progress `0–100`, assessment scores) are validated before database writes.
- Database credentials are loaded from environment variables via `python-dotenv`.
