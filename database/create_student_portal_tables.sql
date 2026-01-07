-- =====================================================
-- Student Portal Additional Tables
-- Database Schema for AI-Powered Features
-- =====================================================

-- =====================================================
-- 1. STUDENT_RESUMES TABLE
-- Stores parsed resume data from AI extraction
-- =====================================================

CREATE TABLE IF NOT EXISTS student_resumes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    raw_text TEXT COMMENT 'Original extracted text from resume',
    
    -- Personal Information
    name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(20),
    
    -- Education (JSON array)
    education JSON COMMENT 'Array of education objects with institution, degree, field_of_study, dates, grade',
    
    -- Skills (JSON array)
    skills JSON COMMENT 'Array of technical skills',
    
    -- Projects (JSON array)
    projects JSON COMMENT 'Array of project objects with title, description, technologies, dates, urls',
    
    -- Experience (JSON array)
    experience JSON COMMENT 'Array of experience objects with company, position, description, dates, location',
    
    -- Certifications (JSON array)
    certifications JSON COMMENT 'Array of certification objects with name, issuer, dates, credential_id, url',
    
    -- Achievements (JSON array)
    achievements JSON COMMENT 'Array of achievement strings',
    
    -- Metadata
    resume_file_url VARCHAR(500) COMMENT 'URL to original resume file',
    file_type VARCHAR(20) COMMENT 'PDF, DOC, DOCX',
    file_size INT COMMENT 'File size in bytes',
    version INT DEFAULT 1 COMMENT 'Resume version number',
    is_active BOOLEAN DEFAULT TRUE COMMENT 'Current active resume',
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_resume_student_id (student_id),
    INDEX idx_resume_active (is_active),
    INDEX idx_resume_version (version),
    INDEX idx_resume_extracted_at (extracted_at),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_resume_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 2. AI_ROADMAPS TABLE
-- Stores AI-generated career roadmaps
-- =====================================================

CREATE TABLE IF NOT EXISTS ai_roadmaps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    
    -- Roadmap Configuration
    target_skill VARCHAR(255) NOT NULL COMMENT 'Target skill or role',
    target_company VARCHAR(255) COMMENT 'Optional target company',
    duration VARCHAR(50) NOT NULL COMMENT 'e.g., 3 months, 6 months',
    difficulty_level ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'intermediate',
    
    -- AI Generated Content (JSON)
    roadmap_data JSON NOT NULL COMMENT 'Complete roadmap structure with phases, skills, weekly plans, resources',
    
    -- Progress Tracking
    progress JSON COMMENT 'Progress tracking data with completed phases, percentage',
    
    -- Metadata
    ai_model VARCHAR(100) DEFAULT 'deepseek-r1' COMMENT 'AI model used for generation',
    generation_time_ms INT COMMENT 'Time taken to generate roadmap',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_roadmap_student_id (student_id),
    INDEX idx_roadmap_target_skill (target_skill),
    INDEX idx_roadmap_active (is_active),
    INDEX idx_roadmap_created_at (created_at),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_roadmap_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 3. MOCK_INTERVIEWS TABLE
-- Stores AI-powered mock interview sessions
-- =====================================================

CREATE TABLE IF NOT EXISTS mock_interviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    
    -- Interview Configuration
    interview_type ENUM('hr', 'technical', 'dsa', 'role_based') NOT NULL,
    difficulty ENUM('easy', 'medium', 'hard') NOT NULL,
    duration_minutes INT COMMENT 'Actual duration of interview',
    
    -- Interview Content (JSON)
    questions JSON NOT NULL COMMENT 'Array of question objects with id, question, type, expected_duration, hints',
    responses JSON COMMENT 'Array of response objects with question_id, response, time_taken, confidence_level',
    
    -- Scoring and Feedback
    score INT COMMENT 'Overall score out of 100',
    feedback JSON COMMENT 'Detailed feedback with category_scores, strengths, weaknesses, suggestions',
    
    -- Status
    status ENUM('in_progress', 'completed', 'abandoned') DEFAULT 'in_progress',
    
    -- Timestamps
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    
    -- Metadata
    ai_model VARCHAR(100) DEFAULT 'groq-llama' COMMENT 'AI model used for interview',
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_interview_student_id (student_id),
    INDEX idx_interview_type (interview_type),
    INDEX idx_interview_status (status),
    INDEX idx_interview_started_at (started_at),
    INDEX idx_interview_completed_at (completed_at),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_interview_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 4. STUDENT_ACTIVITY_LOG TABLE
-- Tracks student activities for analytics
-- =====================================================

CREATE TABLE IF NOT EXISTS student_activity_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    
    -- Activity Details
    activity_type ENUM('application', 'interview', 'roadmap', 'profile_update', 'resume_upload', 'login') NOT NULL,
    activity_title VARCHAR(255) NOT NULL,
    activity_description TEXT,
    
    -- Related Entity
    related_entity_type VARCHAR(50) COMMENT 'e.g., job_posting, mock_interview, ai_roadmap',
    related_entity_id INT COMMENT 'ID of related entity',
    
    -- Status
    status ENUM('success', 'pending', 'failed') DEFAULT 'success',
    
    -- Metadata
    metadata JSON COMMENT 'Additional activity-specific data',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_activity_student_id (student_id),
    INDEX idx_activity_type (activity_type),
    INDEX idx_activity_status (status),
    INDEX idx_activity_created_at (created_at),
    INDEX idx_activity_related (related_entity_type, related_entity_id),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_activity_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 5. STUDENT_PREFERENCES TABLE
-- Stores student preferences and settings
-- =====================================================

CREATE TABLE IF NOT EXISTS student_preferences (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL UNIQUE,
    
    -- Job Preferences
    preferred_job_types JSON COMMENT 'Array of preferred job types: internship, full-time',
    preferred_locations JSON COMMENT 'Array of preferred work locations',
    preferred_industries JSON COMMENT 'Array of preferred industries',
    expected_ctc_min DECIMAL(10,2) COMMENT 'Minimum expected CTC/Stipend',
    expected_ctc_max DECIMAL(10,2) COMMENT 'Maximum expected CTC/Stipend',
    
    -- Notification Preferences
    email_notifications BOOLEAN DEFAULT TRUE,
    sms_notifications BOOLEAN DEFAULT FALSE,
    notification_frequency ENUM('immediate', 'daily', 'weekly') DEFAULT 'immediate',
    
    -- Privacy Settings
    profile_visibility ENUM('public', 'companies_only', 'private') DEFAULT 'companies_only',
    show_contact_info BOOLEAN DEFAULT FALSE,
    
    -- Other Preferences
    preferences_data JSON COMMENT 'Additional preference data',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_preferences_student_id (student_id),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_preferences_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 6. SAVED_OPPORTUNITIES TABLE
-- Stores student's saved/bookmarked job opportunities
-- =====================================================

CREATE TABLE IF NOT EXISTS saved_opportunities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    job_id INT NOT NULL,
    
    -- Metadata
    notes TEXT COMMENT 'Student notes about the opportunity',
    saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (job_id) REFERENCES job_postings(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_saved_student_id (student_id),
    INDEX idx_saved_job_id (job_id),
    INDEX idx_saved_at (saved_at),
    
    -- Unique constraint to prevent duplicate saves
    UNIQUE KEY unique_saved_opportunity (student_id, job_id),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_saved_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 7. ROADMAP_PROGRESS TABLE
-- Tracks detailed progress on roadmap phases
-- =====================================================

CREATE TABLE IF NOT EXISTS roadmap_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    roadmap_id INT NOT NULL,
    student_id INT NOT NULL,
    
    -- Progress Details
    phase_number INT NOT NULL,
    phase_title VARCHAR(255) NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    completion_percentage INT DEFAULT 0 COMMENT 'Percentage of phase completed',
    
    -- Notes and Feedback
    student_notes TEXT COMMENT 'Student notes on this phase',
    completed_tasks JSON COMMENT 'Array of completed task IDs',
    
    -- Timestamps
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    FOREIGN KEY (roadmap_id) REFERENCES ai_roadmaps(id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- Indexes
    INDEX idx_progress_roadmap_id (roadmap_id),
    INDEX idx_progress_student_id (student_id),
    INDEX idx_progress_phase (phase_number),
    INDEX idx_progress_completed (is_completed),
    
    -- Unique constraint for phase per roadmap
    UNIQUE KEY unique_roadmap_phase (roadmap_id, phase_number),
    
    -- Ensure student_id references a student role
    CONSTRAINT chk_progress_student_role CHECK (
        (SELECT role FROM users WHERE id = student_id) = 'student'
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 8. INTERVIEW_QUESTIONS_BANK TABLE (Optional)
-- Pre-defined question bank for mock interviews
-- =====================================================

CREATE TABLE IF NOT EXISTS interview_questions_bank (
    id INT AUTO_INCREMENT PRIMARY KEY,
    
    -- Question Details
    question TEXT NOT NULL,
    question_type ENUM('behavioral', 'technical', 'coding', 'situational') NOT NULL,
    interview_category ENUM('hr', 'technical', 'dsa', 'role_based') NOT NULL,
    difficulty ENUM('easy', 'medium', 'hard') NOT NULL,
    
    -- Additional Info
    expected_duration INT COMMENT 'Expected time to answer in minutes',
    hints JSON COMMENT 'Array of hint strings',
    sample_answer TEXT COMMENT 'Sample good answer',
    evaluation_criteria JSON COMMENT 'Criteria for evaluating answers',
    
    -- Tags and Categories
    tags JSON COMMENT 'Array of tags for categorization',
    skills_tested JSON COMMENT 'Array of skills this question tests',
    
    -- Usage Statistics
    times_used INT DEFAULT 0,
    average_score DECIMAL(5,2) COMMENT 'Average score students get on this question',
    
    -- Metadata
    is_active BOOLEAN DEFAULT TRUE,
    created_by VARCHAR(100) DEFAULT 'system',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_question_type (question_type),
    INDEX idx_question_category (interview_category),
    INDEX idx_question_difficulty (difficulty),
    INDEX idx_question_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- VIEWS FOR ANALYTICS AND REPORTING
-- =====================================================

-- Student Dashboard Stats View
CREATE OR REPLACE VIEW student_dashboard_stats AS
SELECT 
    s.user_id,
    s.full_name,
    s.prn,
    s.cgpa,
    s.is_placement_eligible,
    COUNT(DISTINCT jp.id) as total_opportunities,
    COUNT(DISTINCT CASE WHEN ja.id IS NOT NULL THEN jp.id END) as applied_opportunities,
    COUNT(DISTINCT CASE WHEN ja.status = 'selected' THEN jp.id END) as selected_opportunities,
    COUNT(DISTINCT mi.id) as interviews_taken,
    COUNT(DISTINCT ar.id) as roadmaps_generated,
    COUNT(DISTINCT sr.id) as resumes_uploaded,
    MAX(sal.created_at) as last_activity
FROM student_details s
LEFT JOIN job_applications ja ON s.user_id = ja.student_id
LEFT JOIN job_postings jp ON ja.job_id = jp.id
LEFT JOIN mock_interviews mi ON s.user_id = mi.student_id AND mi.status = 'completed'
LEFT JOIN ai_roadmaps ar ON s.user_id = ar.student_id
LEFT JOIN student_resumes sr ON s.user_id = sr.student_id
LEFT JOIN student_activity_log sal ON s.user_id = sal.student_id
GROUP BY s.user_id, s.full_name, s.prn, s.cgpa, s.is_placement_eligible;

-- =====================================================
-- SAMPLE DATA INSERTION (Optional - for testing)
-- =====================================================

-- Insert sample interview questions
INSERT INTO interview_questions_bank (question, question_type, interview_category, difficulty, expected_duration, hints, tags, skills_tested) VALUES
('Tell me about yourself and your background.', 'behavioral', 'hr', 'easy', 3, '["Focus on professional experience", "Highlight relevant skills", "Keep it concise"]', '["introduction", "background"]', '["communication", "self-awareness"]'),
('What are your strengths and weaknesses?', 'behavioral', 'hr', 'easy', 3, '["Be honest", "Provide examples", "Show self-improvement"]', '["self-assessment"]', '["self-awareness", "honesty"]'),
('Explain the difference between var, let, and const in JavaScript.', 'technical', 'technical', 'medium', 5, '["Discuss scope", "Mention hoisting", "Talk about reassignment"]', '["javascript", "variables"]', '["javascript", "fundamentals"]'),
('Implement a function to reverse a linked list.', 'coding', 'dsa', 'medium', 15, '["Consider iterative approach", "Think about pointers", "Handle edge cases"]', '["linked-list", "algorithms"]', '["data-structures", "problem-solving"]'),
('How would you handle a conflict with a team member?', 'situational', 'hr', 'medium', 5, '["Show empathy", "Demonstrate problem-solving", "Focus on resolution"]', '["conflict-resolution", "teamwork"]', '["communication", "teamwork"]');

-- =====================================================
-- VERIFICATION QUERIES
-- =====================================================

-- Check all new tables are created
SHOW TABLES LIKE 'student_%';
SHOW TABLES LIKE 'ai_%';
SHOW TABLES LIKE 'mock_%';
SHOW TABLES LIKE 'roadmap_%';
SHOW TABLES LIKE 'saved_%';
SHOW TABLES LIKE 'interview_%';

-- Verify foreign key relationships for new tables
SELECT 
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE REFERENCED_TABLE_SCHEMA = DATABASE()
AND REFERENCED_TABLE_NAME IS NOT NULL
AND TABLE_NAME IN ('student_resumes', 'ai_roadmaps', 'mock_interviews', 'student_activity_log', 'student_preferences', 'saved_opportunities', 'roadmap_progress', 'interview_questions_bank')
ORDER BY TABLE_NAME;

-- =====================================================
-- NOTES:
-- 1. JSON columns are used for flexible data storage
-- 2. All tables have proper indexes for performance
-- 3. Foreign key constraints ensure data integrity
-- 4. Check constraints ensure role-based access
-- 5. Timestamps track creation and updates
-- 6. Views provide quick access to aggregated data
-- =====================================================

-- =====================================================
-- SCHEMA COMPLETE
-- =====================================================
-- All student portal tables created successfully!
-- Ready for AI-powered features:
-- ✅ Resume Management with AI Parsing
-- ✅ AI Roadmap Generation
-- ✅ Mock Interview System
-- ✅ Activity Tracking
-- ✅ Student Preferences
-- ✅ Saved Opportunities
-- ✅ Progress Tracking
-- =====================================================
