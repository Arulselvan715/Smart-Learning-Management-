-- ==========================================================
-- Smart Learning Management & Skill Recommendation Platform
-- Database Schema & Idempotent Sample Seed Data (MySQL 8+)
-- ==========================================================

CREATE DATABASE IF NOT EXISTS smart_learning
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE smart_learning;

-- 1. Job Roles
CREATE TABLE IF NOT EXISTS job_roles (
    role_id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Skills
CREATE TABLE IF NOT EXISTS skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    skill_name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL DEFAULT 'General'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Learners
CREATE TABLE IF NOT EXISTS learners (
    learner_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    bio TEXT NULL,
    experience_level ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Beginner',
    target_role_id INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_learners_target_role
        FOREIGN KEY (target_role_id) REFERENCES job_roles(role_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Learner Skills (many-to-many)
CREATE TABLE IF NOT EXISTS learner_skills (
    learner_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency_level ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Beginner',
    PRIMARY KEY (learner_id, skill_id),
    CONSTRAINT fk_learner_skills_learner
        FOREIGN KEY (learner_id) REFERENCES learners(learner_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_learner_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Role Required Skills (many-to-many)
CREATE TABLE IF NOT EXISTS role_skills (
    role_id INT NOT NULL,
    skill_id INT NOT NULL,
    importance ENUM('Core', 'Recommended') NOT NULL DEFAULT 'Core',
    PRIMARY KEY (role_id, skill_id),
    CONSTRAINT fk_role_skills_role
        FOREIGN KEY (role_id) REFERENCES job_roles(role_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_role_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Courses Catalogue
CREATE TABLE IF NOT EXISTS courses (
    course_id INT AUTO_INCREMENT PRIMARY KEY,
    course_name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    difficulty ENUM('Beginner', 'Intermediate', 'Advanced') NOT NULL DEFAULT 'Beginner',
    duration_hours INT NOT NULL,
    CONSTRAINT chk_courses_duration CHECK (duration_hours > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Course-to-Skill Mapping (many-to-many)
CREATE TABLE IF NOT EXISTS course_skills (
    course_id INT NOT NULL,
    skill_id INT NOT NULL,
    PRIMARY KEY (course_id, skill_id),
    CONSTRAINT fk_course_skills_course
        FOREIGN KEY (course_id) REFERENCES courses(course_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_course_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Enrollments (one active/historical record per learner + course)
CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    learner_id INT NOT NULL,
    course_id INT NOT NULL,
    progress_percent INT NOT NULL DEFAULT 0,
    status ENUM('In Progress', 'Completed') NOT NULL DEFAULT 'In Progress',
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_learner_course (learner_id, course_id),
    CONSTRAINT chk_enrollments_progress CHECK (progress_percent >= 0 AND progress_percent <= 100),
    CONSTRAINT fk_enrollments_learner
        FOREIGN KEY (learner_id) REFERENCES learners(learner_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_enrollments_course
        FOREIGN KEY (course_id) REFERENCES courses(course_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Assessments
CREATE TABLE IF NOT EXISTS assessments (
    assessment_id INT AUTO_INCREMENT PRIMARY KEY,
    enrollment_id INT NOT NULL,
    assessment_title VARCHAR(150) NOT NULL DEFAULT 'Course Assessment',
    score DECIMAL(6, 2) NOT NULL,
    max_score DECIMAL(6, 2) NOT NULL,
    assessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_assessments_score CHECK (score >= 0 AND max_score > 0 AND score <= max_score),
    CONSTRAINT fk_assessments_enrollment
        FOREIGN KEY (enrollment_id) REFERENCES enrollments(enrollment_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ==========================================================
-- SEED DATA (Idempotent - safe to re-run)
-- ==========================================================

-- Job Roles
INSERT IGNORE INTO job_roles (role_name, description) VALUES
    ('Data Analyst', 'Analyze datasets, build dashboards, and turn raw data into actionable insights.'),
    ('Python Developer', 'Design, build, and maintain backend services and software using Python.'),
    ('Cybersecurity Analyst', 'Monitor networks, assess vulnerabilities, and defend systems against threats.'),
    ('Web Developer', 'Create responsive front-end interfaces and database-backed web applications.'),
    ('Machine Learning Engineer', 'Build, evaluate, and deploy predictive machine learning models.');

-- Skills
INSERT IGNORE INTO skills (skill_name, category) VALUES
    ('Python', 'Programming'),
    ('SQL', 'Data'),
    ('Statistics', 'Data'),
    ('Power BI', 'Data'),
    ('Excel', 'Data'),
    ('Machine Learning', 'AI/ML'),
    ('Data Visualization', 'Data'),
    ('OOP', 'Programming'),
    ('Django', 'Web'),
    ('Git', 'Tools'),
    ('Networking', 'Security'),
    ('Linux', 'Systems'),
    ('Security', 'Security'),
    ('Cryptography', 'Security'),
    ('HTML', 'Web'),
    ('CSS', 'Web'),
    ('JavaScript', 'Web'),
    ('React', 'Web');

-- Role -> Required Skills Mapping
INSERT IGNORE INTO role_skills (role_id, skill_id, importance)
SELECT r.role_id, s.skill_id, 'Core'
FROM job_roles r
JOIN skills s ON (
    (r.role_name = 'Data Analyst' AND s.skill_name IN ('Python', 'SQL', 'Statistics', 'Power BI', 'Excel'))
    OR (r.role_name = 'Python Developer' AND s.skill_name IN ('Python', 'OOP', 'Django', 'SQL', 'Git'))
    OR (r.role_name = 'Cybersecurity Analyst' AND s.skill_name IN ('Networking', 'Linux', 'Python', 'Security', 'Cryptography'))
    OR (r.role_name = 'Web Developer' AND s.skill_name IN ('HTML', 'CSS', 'JavaScript', 'React', 'SQL'))
    OR (r.role_name = 'Machine Learning Engineer' AND s.skill_name IN ('Python', 'Statistics', 'Machine Learning', 'Data Visualization', 'SQL'))
);

-- Courses Catalogue (includes all original courses + courses covering every role skill)
INSERT IGNORE INTO courses (course_name, description, difficulty, duration_hours) VALUES
    ('Statistics for Beginners', 'Learn basic statistics, mean, median, mode and probability.', 'Beginner', 5),
    ('Advanced Statistics', 'Learn advanced statistical methods and data analysis.', 'Advanced', 10),
    ('Power BI Fundamentals', 'Learn dashboards, reports and data visualization.', 'Beginner', 8),
    ('Advanced Power BI', 'Learn advanced DAX, data modeling and reporting.', 'Advanced', 12),
    ('Python Programming', 'Learn Python programming from the basics.', 'Beginner', 10),
    ('Advanced Python', 'Learn advanced Python programming, decorators, and performance.', 'Advanced', 15),
    ('SQL Fundamentals', 'Learn SQL queries, joins, aggregations, and database operations.', 'Beginner', 6),
    ('Machine Learning Basics', 'Understand supervised and unsupervised machine learning algorithms.', 'Intermediate', 12),
    ('Data Visualization', 'Learn how to visualize and present data effectively with Plotly and charts.', 'Intermediate', 7),
    ('Excel for Data Analysis', 'Learn Excel functions, pivot tables, and data analysis techniques.', 'Beginner', 5),
    ('Object-Oriented Programming in Python', 'Master classes, inheritance, polymorphism, and design patterns.', 'Intermediate', 8),
    ('Django Web Development', 'Build full-stack web applications and REST APIs with Django.', 'Intermediate', 14),
    ('Git and Version Control', 'Learn branching, merging, pull requests, and collaborative workflows.', 'Beginner', 4),
    ('Computer Networking Essentials', 'Understand TCP/IP, DNS, HTTP, routing, and network troubleshooting.', 'Beginner', 8),
    ('Linux System Administration', 'Master the Linux command line, permissions, services, and shell scripting.', 'Beginner', 9),
    ('Cybersecurity Fundamentals', 'Learn threat modeling, risk management, and defensive security practices.', 'Intermediate', 10),
    ('Applied Cryptography', 'Understand encryption, hashing, PKI, TLS, and secure key management.', 'Advanced', 11),
    ('HTML5 Foundations', 'Build semantic, accessible web page structures using modern HTML5.', 'Beginner', 4),
    ('Modern CSS and Responsive Design', 'Style responsive layouts with Flexbox, Grid, and modern CSS techniques.', 'Beginner', 6),
    ('JavaScript Essentials', 'Learn core JavaScript, DOM manipulation, events, and async programming.', 'Beginner', 10),
    ('React Frontend Development', 'Build interactive component-based user interfaces with React.', 'Intermediate', 12);

-- Course -> Skill Mapping
INSERT IGNORE INTO course_skills (course_id, skill_id)
SELECT c.course_id, s.skill_id
FROM courses c
JOIN skills s ON (
    (c.course_name = 'Statistics for Beginners' AND s.skill_name = 'Statistics')
    OR (c.course_name = 'Advanced Statistics' AND s.skill_name = 'Statistics')
    OR (c.course_name = 'Power BI Fundamentals' AND s.skill_name = 'Power BI')
    OR (c.course_name = 'Advanced Power BI' AND s.skill_name = 'Power BI')
    OR (c.course_name = 'Python Programming' AND s.skill_name = 'Python')
    OR (c.course_name = 'Advanced Python' AND s.skill_name = 'Python')
    OR (c.course_name = 'SQL Fundamentals' AND s.skill_name = 'SQL')
    OR (c.course_name = 'Machine Learning Basics' AND s.skill_name = 'Machine Learning')
    OR (c.course_name = 'Data Visualization' AND s.skill_name = 'Data Visualization')
    OR (c.course_name = 'Excel for Data Analysis' AND s.skill_name = 'Excel')
    OR (c.course_name = 'Object-Oriented Programming in Python' AND s.skill_name = 'OOP')
    OR (c.course_name = 'Django Web Development' AND s.skill_name = 'Django')
    OR (c.course_name = 'Git and Version Control' AND s.skill_name = 'Git')
    OR (c.course_name = 'Computer Networking Essentials' AND s.skill_name = 'Networking')
    OR (c.course_name = 'Linux System Administration' AND s.skill_name = 'Linux')
    OR (c.course_name = 'Cybersecurity Fundamentals' AND s.skill_name = 'Security')
    OR (c.course_name = 'Applied Cryptography' AND s.skill_name = 'Cryptography')
    OR (c.course_name = 'HTML5 Foundations' AND s.skill_name = 'HTML')
    OR (c.course_name = 'Modern CSS and Responsive Design' AND s.skill_name = 'CSS')
    OR (c.course_name = 'JavaScript Essentials' AND s.skill_name = 'JavaScript')
    OR (c.course_name = 'React Frontend Development' AND s.skill_name = 'React')
);
