CREATE DATABASE IF NOT EXISTS dummy_synapse;

USE dummy_synapse;

-- =========================================
-- EMPLOYEE
-- =========================================

CREATE TABLE employee (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(30),
    github_url VARCHAR(500),
    linkedin_url VARCHAR(500),
    role VARCHAR(150),
    joined_date DATE,
    experience_years DECIMAL(4,1)
);


-- =========================================
-- RESUME
-- =========================================

CREATE TABLE resume (
    resume_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    file_path VARCHAR(500),
    extracted_text LONGTEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id)
        ON DELETE CASCADE
);


-- =========================================
-- DOCUMENT
-- =========================================

CREATE TABLE document (
    document_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    title VARCHAR(255),
    url VARCHAR(500),
    document_type VARCHAR(100),
    extracted_text LONGTEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id)
        ON DELETE CASCADE
);


-- =========================================
-- TECHNOLOGY
-- =========================================

CREATE TABLE technology (
    technology_id INT AUTO_INCREMENT PRIMARY KEY,
    technology_name VARCHAR(150) UNIQUE NOT NULL,
    category VARCHAR(100)
);


-- =========================================
-- EMPLOYEE ↔ TECHNOLOGY
-- =========================================

CREATE TABLE employee_technology (
    employee_id INT NOT NULL,
    technology_id INT NOT NULL,

    PRIMARY KEY (employee_id, technology_id),

    FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id)
        ON DELETE CASCADE,

    FOREIGN KEY (technology_id)
        REFERENCES technology(technology_id)
        ON DELETE CASCADE
);


-- =========================================
-- PROJECT
-- =========================================

CREATE TABLE project (
    project_id INT AUTO_INCREMENT PRIMARY KEY,
    project_name VARCHAR(255) NOT NULL,
    description TEXT,
    team_lead_id INT,

    FOREIGN KEY (team_lead_id)
        REFERENCES employee(employee_id)
        ON DELETE SET NULL
);


-- =========================================
-- REPOSITORY
-- =========================================

CREATE TABLE repository (
    repo_id INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT,
    url VARCHAR(500),
    description TEXT,

    FOREIGN KEY (project_id)
        REFERENCES project(project_id)
        ON DELETE SET NULL
);


-- =========================================
-- CODE CONTRIBUTION
-- =========================================

CREATE TABLE code_contribution (
    contribution_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    repo_id INT,
    technology_id INT,
    commit_message TEXT,
    commit_date DATETIME,

    FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id)
        ON DELETE CASCADE,

    FOREIGN KEY (repo_id)
        REFERENCES repository(repo_id)
        ON DELETE SET NULL,

    FOREIGN KEY (technology_id)
        REFERENCES technology(technology_id)
        ON DELETE SET NULL
);


-- =========================================
-- JIRA ISSUE
-- =========================================

CREATE TABLE jira_issue (
    jira_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    issue_key VARCHAR(100),
    summary TEXT,
    description TEXT,
    issued_at DATETIME,
    resolved_at DATETIME,
    status VARCHAR(50),

    FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id)
        ON DELETE CASCADE
);