-- Remove the redundant company_name column from job_postings table
-- We'll get company name from company_details table via JOIN instead

USE nexus;

-- Remove the company_name column (it's redundant)
ALTER TABLE job_postings DROP COLUMN company_name;

-- Remove the index we created
DROP INDEX idx_job_company_name ON job_postings;

-- Show the updated table structure
DESCRIBE job_postings;