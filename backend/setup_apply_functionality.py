#!/usr/bin/env python3
"""
Setup script to ensure apply functionality works correctly
This script will:
1. Check database connection
2. Ensure all required tables exist
3. Create test users if they don't exist
4. Create sample job postings
5. Test the apply functionality
"""

import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
import requests
import json
from datetime import datetime, timedelta

# Load environment variables
load_dotenv()

def get_db_connection():
    """Get database connection"""
    return mysql.connector.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        port=int(os.getenv('DB_PORT', 3306)),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', ''),
        database=os.getenv('DB_NAME', 'nexus')
    )

def check_and_create_tables():
    """Check if required tables exist and create them if needed"""
    print("🔵 Checking database tables...")
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        # Check if job_applications table exists
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        if not cursor.fetchone():
            print("❌ job_applications table missing - creating it...")
            
            create_table_sql = """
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
                UNIQUE KEY unique_job_student (job_id, student_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """
            
            cursor.execute(create_table_sql)
            print("✅ job_applications table created")
        else:
            print("✅ job_applications table exists")
        
        cursor.close()
        connection.close()
        return True
        
    except Error as e:
        print(f"❌ Database error: {e}")
        return False

def create_test_data():
    """Create test users and job postings"""
    print("🔵 Creating test data...")
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Create test student
        cursor.execute("SELECT id FROM users WHERE email = 'student@college.edu'")
        if not cursor.fetchone():
            print("🔵 Creating test student...")
            from werkzeug.security import generate_password_hash
            
            now = datetime.utcnow()
            hashed_password = generate_password_hash('password123')
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (role, email, password, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """, ('student', 'student@college.edu', hashed_password, now, now))
            
            user_id = cursor.lastrowid
            
            # Insert student details
            cursor.execute("""
                INSERT INTO student_details (user_id, full_name, prn, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, 'Test Student', 'STU12345', now, now))
            
            print("✅ Test student created")
        else:
            print("✅ Test student exists")
        
        # Create test company
        cursor.execute("SELECT id FROM users WHERE email = 'test@company.com'")
        if not cursor.fetchone():
            print("🔵 Creating test company...")
            from werkzeug.security import generate_password_hash
            
            now = datetime.utcnow()
            hashed_password = generate_password_hash('password123')
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (role, email, password, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """, ('company', 'test@company.com', hashed_password, now, now))
            
            user_id = cursor.lastrowid
            
            # Insert company details
            cursor.execute("""
                INSERT INTO company_details (
                    user_id, company_name, company_id, contact_person_name, 
                    contact_person_email, industry, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (user_id, 'Test Tech Solutions', 'TEST12345', 'John Doe', 
                  'test@company.com', 'Information Technology', now, now))
            
            print("✅ Test company created")
        else:
            print("✅ Test company exists")
        
        # Create sample job postings
        cursor.execute("SELECT COUNT(*) as count FROM job_postings WHERE status = 'active'")
        job_count = cursor.fetchone()['count']
        
        if job_count == 0:
            print("🔵 Creating sample job postings...")
            
            # Get company user ID
            cursor.execute("SELECT id FROM users WHERE role = 'company' LIMIT 1")
            company = cursor.fetchone()
            company_id = company['id']
            
            # Sample job data
            sample_jobs = [
                {
                    'title': 'Software Developer Intern',
                    'description': 'Join our development team as an intern and work on exciting projects.',
                    'location': 'Mumbai, India',
                    'job_type': 'internship',
                    'ctc_stipend': 25000,
                    'eligible_departments': '["Computer Science", "Information Technology"]',
                    'minimum_cgpa': 7.5,
                    'passing_year': 2024,
                    'required_skills': '["Python", "JavaScript", "React"]',
                    'backlogs_allowed': False,
                    'selection_rounds': '["Online Test", "Technical Interview", "HR Interview"]',
                    'deadline': (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'),
                    'status': 'active'
                },
                {
                    'title': 'Full Stack Developer',
                    'description': 'Looking for experienced full stack developers to join our team.',
                    'location': 'Bangalore, India',
                    'job_type': 'full-time',
                    'ctc_stipend': 800000,
                    'eligible_departments': '["Computer Science", "Information Technology", "Electronics"]',
                    'minimum_cgpa': 8.0,
                    'passing_year': 2024,
                    'required_skills': '["Node.js", "Angular", "MongoDB", "AWS"]',
                    'backlogs_allowed': True,
                    'selection_rounds': '["Coding Test", "System Design", "Technical Interview"]',
                    'deadline': (datetime.now() + timedelta(days=45)).strftime('%Y-%m-%d'),
                    'status': 'active'
                }
            ]
            
            for job_data in sample_jobs:
                cursor.execute("""
                    INSERT INTO job_postings (
                        company_id, title, description, location, job_type, 
                        ctc_stipend, eligible_departments, minimum_cgpa, passing_year,
                        required_skills, backlogs_allowed, selection_rounds, deadline, status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    company_id,
                    job_data['title'],
                    job_data['description'],
                    job_data['location'],
                    job_data['job_type'],
                    job_data['ctc_stipend'],
                    job_data['eligible_departments'],
                    job_data['minimum_cgpa'],
                    job_data['passing_year'],
                    job_data['required_skills'],
                    job_data['backlogs_allowed'],
                    job_data['selection_rounds'],
                    job_data['deadline'],
                    job_data['status']
                ))
            
            print(f"✅ Created {len(sample_jobs)} sample job postings")
        else:
            print(f"✅ {job_count} active job postings exist")
        
        connection.commit()
        cursor.close()
        connection.close()
        return True
        
    except Error as e:
        print(f"❌ Error creating test data: {e}")
        return False

def test_apply_functionality():
    """Test the apply functionality end-to-end"""
    print("🔵 Testing apply functionality...")
    
    BASE_URL = "http://localhost:5000/api"
    
    try:
        # Login as student
        login_data = {"email": "student@college.edu", "password": "password123"}
        response = requests.post(f"{BASE_URL}/student/login", json=login_data, timeout=10)
        
        if response.status_code != 200:
            print(f"❌ Login failed: {response.status_code} - {response.text}")
            return False
        
        token = response.json().get('token')
        headers = {"Authorization": f"Bearer {token}"}
        print("✅ Student login successful")
        
        # Get opportunities
        response = requests.get(f"{BASE_URL}/student/opportunities", headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"❌ Failed to get opportunities: {response.status_code} - {response.text}")
            return False
        
        opportunities = response.json().get('opportunities', [])
        print(f"✅ Found {len(opportunities)} opportunities")
        
        if not opportunities:
            print("❌ No opportunities found")
            return False
        
        # Try to apply to first opportunity
        opp_id = opportunities[0]['id']
        response = requests.post(f"{BASE_URL}/student/opportunity/{opp_id}/apply", json={}, headers=headers, timeout=10)
        
        if response.status_code == 201:
            print("✅ Application submitted successfully!")
            return True
        elif response.status_code == 400 and 'Already applied' in response.text:
            print("✅ Already applied (expected behavior)")
            return True
        else:
            print(f"❌ Apply failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Setting up Apply Functionality")
    print("=" * 50)
    
    # Check database tables
    if not check_and_create_tables():
        print("❌ Database setup failed")
        return
    
    # Create test data
    if not create_test_data():
        print("❌ Test data creation failed")
        return
    
    # Test functionality
    if test_apply_functionality():
        print("=" * 50)
        print("🎉 Apply functionality setup completed successfully!")
        print("\n📝 Test credentials:")
        print("   Student: student@college.edu / password123")
        print("   Company: test@company.com / password123")
        print("\n🚀 You can now test the apply functionality in the frontend!")
    else:
        print("=" * 50)
        print("❌ Apply functionality test failed")
        print("\n🔧 Make sure:")
        print("   1. Backend server is running: python backend/app.py")
        print("   2. Database is accessible")
        print("   3. All environment variables are set correctly")

if __name__ == "__main__":
    main()