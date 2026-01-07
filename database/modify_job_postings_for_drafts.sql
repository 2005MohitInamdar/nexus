-- Modify job_postings table to allow NULL values for draft jobs
-- This allows saving incomplete job postings as drafts

ALTER TABLE job_postings 
MODIFY COLUMN description TEXT NULL,
MODIFY COLUMN location VARCHAR(255) NULL,
MODIFY COLUMN deadline DATE NULL;

-- Note: title and job_type remain NOT NULL as they are minimum requirements even for drafts
