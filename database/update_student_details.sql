-- =====================================================
-- Update student_details table for Student Portal
-- Add missing fields required by frontend interfaces
-- =====================================================

-- Add missing columns to student_details table
ALTER TABLE student_details 
ADD COLUMN IF NOT EXISTS passing_year YEAR COMMENT 'Expected graduation year',
ADD COLUMN IF NOT EXISTS profile_completeness INT DEFAULT 0 COMMENT 'Profile completion percentage (0-100)';

-- Update the skills column to be more flexible (if not already JSON)
-- Note: This will only work if the column doesn't contain data or contains valid JSON
-- ALTER TABLE student_details MODIFY COLUMN skills JSON COMMENT 'JSON array of technical skills';

-- Create indexes for new columns
CREATE INDEX IF NOT EXISTS idx_student_passing_year ON student_details(passing_year);
CREATE INDEX IF NOT EXISTS idx_student_completeness ON student_details(profile_completeness);

-- =====================================================
-- Update job_postings table for better compatibility
-- =====================================================

-- Ensure job_postings has all required fields
ALTER TABLE job_postings 
ADD COLUMN IF NOT EXISTS company_name VARCHAR(255) COMMENT 'Company name for easier queries',
ADD COLUMN IF NOT EXISTS company_logo VARCHAR(500) COMMENT 'Company logo URL';

-- Add index for company_name
CREATE INDEX IF NOT EXISTS idx_job_company_name ON job_postings(company_name);

-- =====================================================
-- Create trigger to calculate profile completeness
-- =====================================================

DELIMITER //

CREATE TRIGGER IF NOT EXISTS calculate_profile_completeness
    BEFORE UPDATE ON student_details
    FOR EACH ROW
BEGIN
    DECLARE completeness INT DEFAULT 0;
    
    -- Basic Information (20 points)
    IF NEW.full_name IS NOT NULL AND NEW.full_name != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.phone IS NOT NULL AND NEW.phone != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.date_of_birth IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.address IS NOT NULL AND NEW.address != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    -- Academic Information (30 points)
    IF NEW.department IS NOT NULL AND NEW.department != '' THEN
        SET completeness = completeness + 10;
    END IF;
    
    IF NEW.year IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.semester IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.cgpa IS NOT NULL AND NEW.cgpa > 0 THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.passing_year IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    -- Skills (20 points)
    IF NEW.skills IS NOT NULL AND NEW.skills != '' AND NEW.skills != '[]' THEN
        SET completeness = completeness + 20;
    END IF;
    
    -- Resume (20 points)
    IF NEW.resume_url IS NOT NULL AND NEW.resume_url != '' THEN
        SET completeness = completeness + 20;
    END IF;
    
    -- Profile Picture (10 points)
    IF NEW.profile_picture_url IS NOT NULL AND NEW.profile_picture_url != '' THEN
        SET completeness = completeness + 10;
    END IF;
    
    -- Set the calculated completeness
    SET NEW.profile_completeness = completeness;
END//

DELIMITER ;

-- =====================================================
-- Create trigger for INSERT as well
-- =====================================================

DELIMITER //

CREATE TRIGGER IF NOT EXISTS calculate_profile_completeness_insert
    BEFORE INSERT ON student_details
    FOR EACH ROW
BEGIN
    DECLARE completeness INT DEFAULT 0;
    
    -- Basic Information (20 points)
    IF NEW.full_name IS NOT NULL AND NEW.full_name != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.phone IS NOT NULL AND NEW.phone != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.date_of_birth IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.address IS NOT NULL AND NEW.address != '' THEN
        SET completeness = completeness + 5;
    END IF;
    
    -- Academic Information (30 points)
    IF NEW.department IS NOT NULL AND NEW.department != '' THEN
        SET completeness = completeness + 10;
    END IF;
    
    IF NEW.year IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.semester IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.cgpa IS NOT NULL AND NEW.cgpa > 0 THEN
        SET completeness = completeness + 5;
    END IF;
    
    IF NEW.passing_year IS NOT NULL THEN
        SET completeness = completeness + 5;
    END IF;
    
    -- Skills (20 points)
    IF NEW.skills IS NOT NULL AND NEW.skills != '' AND NEW.skills != '[]' THEN
        SET completeness = completeness + 20;
    END IF;
    
    -- Resume (20 points)
    IF NEW.resume_url IS NOT NULL AND NEW.resume_url != '' THEN
        SET completeness = completeness + 20;
    END IF;
    
    -- Profile Picture (10 points)
    IF NEW.profile_picture_url IS NOT NULL AND NEW.profile_picture_url != '' THEN
        SET completeness = completeness + 10;
    END IF;
    
    -- Set the calculated completeness
    SET NEW.profile_completeness = completeness;
END//

DELIMITER ;

-- =====================================================
-- Update existing records to calculate completeness
-- =====================================================

-- Trigger a recalculation for existing records
UPDATE student_details SET updated_at = updated_at;

-- =====================================================
-- Verification queries
-- =====================================================

-- Check the updated table structure
DESCRIBE student_details;

-- Check profile completeness calculation
SELECT 
    full_name,
    profile_completeness,
    CASE 
        WHEN profile_completeness >= 80 THEN 'Complete'
        WHEN profile_completeness >= 60 THEN 'Good'
        WHEN profile_completeness >= 40 THEN 'Needs Work'
        ELSE 'Incomplete'
    END as completeness_status
FROM student_details
ORDER BY profile_completeness DESC;

-- =====================================================
-- NOTES:
-- 1. Profile completeness is automatically calculated
-- 2. Triggers ensure consistency on INSERT/UPDATE
-- 3. New indexes improve query performance
-- 4. Compatible with existing data
-- =====================================================