-- InterviewPro AI – MySQL Database Schema
-- Normalized relational design for users, profiles, interviews, questions, answers, evaluations, and reports.

CREATE DATABASE IF NOT EXISTS interviewpro_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE interviewpro_ai;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_profiles (
    profile_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    target_role VARCHAR(100) NULL,
    skills JSON NULL,
    experience_level VARCHAR(50) NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_profiles_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS interviews (
    interview_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    role VARCHAR(100) NOT NULL,
    experience_level VARCHAR(50) NOT NULL DEFAULT 'Fresher',
    difficulty VARCHAR(30) NOT NULL,
    interview_type VARCHAR(30) NOT NULL,
    duration INT NOT NULL,
    topics JSON NULL,
    resume_summary TEXT NULL,
    job_description TEXT NULL,
    voice_consent BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(30) NOT NULL DEFAULT 'created',
    started_at DATETIME NULL,
    ended_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_interviews_user_status (user_id, status),
    CONSTRAINT fk_interviews_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS questions (
    question_id INT AUTO_INCREMENT PRIMARY KEY,
    interview_id INT NOT NULL,
    question_text TEXT NOT NULL,
    topic VARCHAR(100) NOT NULL,
    difficulty VARCHAR(30) NOT NULL,
    sequence_no INT NOT NULL,
    is_follow_up BOOLEAN NOT NULL DEFAULT FALSE,
    parent_question_id INT NULL,
    question_type VARCHAR(30) NOT NULL DEFAULT 'conceptual',
    coding_metadata JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_questions_interview_seq (interview_id, sequence_no),
    CONSTRAINT fk_questions_interview
        FOREIGN KEY (interview_id) REFERENCES interviews(interview_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_questions_parent
        FOREIGN KEY (parent_question_id) REFERENCES questions(question_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS answers (
    answer_id INT AUTO_INCREMENT PRIMARY KEY,
    question_id INT NOT NULL UNIQUE,
    answer_text TEXT NOT NULL,
    transcript TEXT NULL,
    submitted_code TEXT NULL,
    code_language VARCHAR(20) NULL,
    execution_result JSON NULL,
    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_answers_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS evaluations (
    evaluation_id INT AUTO_INCREMENT PRIMARY KEY,
    answer_id INT NOT NULL UNIQUE,
    score DECIMAL(4,2) NOT NULL,
    rubric_scores JSON NOT NULL,
    feedback TEXT NOT NULL,
    strengths JSON NOT NULL,
    missing_concepts JSON NOT NULL,
    ideal_answer TEXT NOT NULL,
    suggestions JSON NOT NULL,
    prompt_version VARCHAR(30) NOT NULL DEFAULT 'v1',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_evaluations_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reports (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    interview_id INT NOT NULL UNIQUE,
    overall_score DECIMAL(5,2) NOT NULL,
    category_scores JSON NOT NULL,
    topic_scores JSON NOT NULL,
    summary TEXT NOT NULL,
    recommendations JSON NOT NULL,
    generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reports_interview
        FOREIGN KEY (interview_id) REFERENCES interviews(interview_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    token_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(128) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_reset_tokens_user (user_id),
    CONSTRAINT fk_reset_tokens_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;
