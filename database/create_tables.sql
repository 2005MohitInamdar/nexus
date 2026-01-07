-- =====================================================
-- Student Placement Portal Database Schema
-- MySQL Database Creation Script
-- =====================================================

-- Create database (optional - uncomment if needed)
-- CREATE DATABASE IF NOT EXISTS student_placement_portal;
-- USE student_placement_portal;

-- =====================================================
-- 1. USERS TABLE (Common table for all roles)
-- =====================================================

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role ENUM('student', 'company', 'tnp') NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL COMMENT 'Hashed password',
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_users_role (role),
    INDEX idx_users_email (email),
    INDEX idx_users_active (is_active),
    INDEX idx_users_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 2. STUDENT_DETAILS TABLE
-- =====================================================

CREATE TABLE student_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    prn VARCHAR(50) NOT NULL UNIQUE COMMENT 'Permanent Registration Number',
    phone VARCHAR(20),
    department VARCHAR(100),
    year ENUM('1', '2', '3', '4') COMMENT 'Academic year',
    semester ENUM('1', '2', '3', '4', '5', '6', '7', '8') COMMENT 'Current semester',
    date_of_birth DATE,
    address TEXT,
    cgpa DECIMAL(4,2) COMMENT 'Cumulative GPA out of 10',
    skills TEXT COMMENT 'JSON array of skills',
    resume_url VARCHAR(500) COMMENT 'URL to uploaded resume',
    profile_picture_url VARCHAR(500),
    is_placement_eligible BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_student_user_id (user_id),
    INDEX idx_student_prn (prn),
    INDEX idx_student_department (department),
    INDEX idx_student_year (year),
    INDEX idx_student_eligible (is_placement_eligible),
    
    -- Ensure user_id references a student role
    CONSTRAINT chk_student_role CHECK (
        (SELECT role FROM users WHERE id = user_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 3. COMPANY_DETAILS TABLE
-- =====================================================

CREATE TABLE company_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    company_name VARCHAR(255) NOT NULL,
    company_id VARCHAR(50) NOT NULL UNIQUE COMMENT 'Company registration/identification number',
    contact_person_name VARCHAR(255) NOT NULL,
    contact_person_phone VARCHAR(20),
    contact_person_email VARCHAR(255),
    industry VARCHAR(100) NOT NULL,
    website VARCHAR(255),
    company_size ENUM('startup', 'small', 'medium', 'large', 'enterprise') DEFAULT 'medium',
    headquarters_location VARCHAR(255),
    company_description TEXT,
    logo_url VARCHAR(500),
    is_verified BOOLEAN DEFAULT FALSE COMMENT 'Admin verification status',
    verification_documents TEXT COMMENT 'JSON array of document URLs',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_company_user_id (user_id),
    INDEX idx_company_id (company_id),
    INDEX idx_company_name (company_name),
    INDEX idx_company_industry (industry),
    INDEX idx_company_verified (is_verified),
    INDEX idx_company_size (company_size),
    
    -- Ensure user_id references a company role
    CONSTRAINT chk_company_role CHECK (
        (SELECT role FROM users WHERE id = user_id) = 'company'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 4. TNP_DETAILS TABLE (Training & Placement Officials)
-- =====================================================

CREATE TABLE tnp_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    employee_id VARCHAR(50) NOT NULL UNIQUE COMMENT 'Staff/Employee identification number',
    department VARCHAR(100) NOT NULL COMMENT 'e.g., Training & Placement Cell',
    designation VARCHAR(100) NOT NULL COMMENT 'e.g., TPO, Assistant TPO, Coordinator',
    access_code VARCHAR(255) NOT NULL COMMENT 'System-provided access code for registration',
    phone VARCHAR(20),
    office_location VARCHAR(255),
    permissions TEXT COMMENT 'JSON array of specific permissions',
    is_super_admin BOOLEAN DEFAULT FALSE COMMENT 'Super admin privileges',
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_tnp_user_id (user_id),
    INDEX idx_tnp_employee_id (employee_id),
    INDEX idx_tnp_department (department),
    INDEX idx_tnp_designation (designation),
    INDEX idx_tnp_super_admin (is_super_admin),
    
    -- Ensure user_id references a tnp role
    CONSTRAINT chk_tnp_role CHECK (
        (SELECT role FROM users WHERE id = user_id) = 'tnp'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 5. JOB_POSTINGS TABLE
-- =====================================================

CREATE TABLE job_postings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    location VARCHAR(255) NOT NULL,
    job_type ENUM('internship', 'full-time') NOT NULL,
    ctc_stipend DECIMAL(10,2),
    eligible_departments TEXT COMMENT 'JSON array of departments',
    minimum_cgpa DECIMAL(3,2),
    passing_year YEAR,
    required_skills TEXT COMMENT 'JSON array of skills',
    backlogs_allowed BOOLEAN DEFAULT FALSE,
    selection_rounds TEXT COMMENT 'JSON array of selection rounds',
    deadline DATE NOT NULL,
    status ENUM('draft', 'active', 'closed') DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (company_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_job_company_id (company_id),
    INDEX idx_job_status (status),
    INDEX idx_job_deadline (deadline),
    INDEX idx_job_type (job_type),
    
    -- Ensure company_id references a company role
    CONSTRAINT chk_job_company_role CHECK (
        (SELECT role FROM users WHERE id = company_id) = 'company'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 6. JOB_APPLICATIONS TABLE
-- =====================================================

CREATE TABLE job_applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    student_id INT NOT NULL,
    status ENUM('applied', 'shortlisted', 'rejected', 'selected') DEFAULT 'applied',
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    notes TEXT COMMENT 'Company notes about the application',
    
    -- Foreign Key Constraints
    FOREIGN KEY (job_id) REFERENCES job_postings(id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_application_job_id (job_id),
    INDEX idx_application_student_id (student_id),
    INDEX idx_application_status (status),
    INDEX idx_application_applied_at (applied_at),
    
    -- Unique constraint to prevent duplicate applications
    UNIQUE KEY unique_job_student (job_id, student_id),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_application_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- ADDITIONAL UTILITY TABLES (Optional but Recommended)
-- =====================================================

-- Password Reset Tokens Table
CREATE TABLE password_reset_tokens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_token (token),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Email Verification Tokens Table
CREATE TABLE email_verification_tokens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_token (token),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- DATABASE READY FOR FRONTEND DATA
-- =====================================================
-- All tables created successfully.
-- Ready to receive data from frontend signup forms.

-- =====================================================
-- USEFUL QUERIES FOR VERIFICATION
-- =====================================================

-- Check all tables are created
SHOW TABLES;

-- Verify foreign key relationships
SELECT 
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE REFERENCED_TABLE_SCHEMA = DATABASE()
AND REFERENCED_TABLE_NAME IS NOT NULL;

-- Check indexes
SELECT 
    TABLE_NAME,
    INDEX_NAME,
    COLUMN_NAME,
    NON_UNIQUE
FROM INFORMATION_SCHEMA.STATISTICS
WHERE TABLE_SCHEMA = DATABASE()
ORDER BY TABLE_NAME, INDEX_NAME;

-- =====================================================
-- NOTES:
-- 1. All passwords should be hashed using bcrypt or similar
-- 2. Consider adding audit trails for sensitive operations
-- 3. Implement proper backup and recovery procedures
-- 4. Use environment variables for database credentials
-- 5. Consider adding soft delete functionality if needed
-- =====================================================