-- Add additional fields to company_details table for enhanced profile management

ALTER TABLE company_details 
ADD COLUMN city VARCHAR(100) AFTER headquarters_location,
ADD COLUMN state VARCHAR(100) AFTER city,
ADD COLUMN pincode VARCHAR(10) AFTER state,
ADD COLUMN established_year YEAR AFTER pincode;

-- Add indexes for the new fields
ALTER TABLE company_details 
ADD INDEX idx_company_city (city),
ADD INDEX idx_company_state (state),
ADD INDEX idx_company_established_year (established_year);