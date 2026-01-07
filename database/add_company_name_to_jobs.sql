-- Add company_name field to job_postings table
-- This allows storing the company name directly in job postings for easier display
-- while maintaining the company_id relationship for data integrity

USE nexus;

-- Add company_name column to job_postings table
ALTER TABLE job_postings 
ADD COLUMN company_name VARCHAR(255) NOT NULL DEFAULT '' 
AFTER company_id;

-- Update existing records with company names from company_details table
UPDATE job_postings jp
JOIN company_details cd ON jp.company_id = cd.user_id
SET jp.company_name = cd.company_name
WHERE cd.company_name IS NOT NULL;

-- Add index for better query performance
CREATE INDEX idx_job_company_name ON job_postings(company_name);

-- Show the updated table structure
DESCRIBE job_postings;