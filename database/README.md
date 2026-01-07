# Student Placement Portal Database Schema

This directory contains the database schema and setup scripts for the Student Placement Portal application with AI-powered features.

## Database Structure

The database is designed to support a multi-role system with three types of users:
- **Students**: Users seeking placement opportunities with AI-powered features
- **Companies**: Organizations offering job positions
- **T&P Officials**: Training & Placement administrators

## Tables Overview

### Core Tables

### 1. `users` (Main Authentication Table)
- **Purpose**: Central authentication and role management
- **Key Fields**: `id`, `role`, `email`, `password`, `created_at`, `updated_at`
- **Roles**: `student`, `company`, `tnp`

### 2. `student_details`
- **Purpose**: Extended profile information for students
- **Key Fields**: `user_id`, `full_name`, `prn`, `department`, `year`, `semester`, `cgpa`, `passing_year`, `profile_completeness`
- **Unique Constraints**: `prn` (Permanent Registration Number)
- **New Features**: Automated profile completeness calculation

### 3. `company_details`
- **Purpose**: Company profile and contact information
- **Key Fields**: `user_id`, `company_name`, `company_id`, `industry`, `contact_person_name`
- **Unique Constraints**: `company_id`

### 4. `tnp_details`
- **Purpose**: Training & Placement official information
- **Key Fields**: `user_id`, `full_name`, `employee_id`, `department`, `designation`
- **Unique Constraints**: `employee_id`

### 5. `job_postings`
- **Purpose**: Job opportunities posted by companies
- **Key Fields**: `id`, `company_id`, `title`, `description`, `location`, `job_type`, `ctc_stipend`
- **Features**: Eligibility criteria, selection rounds, deadline management

### 6. `job_applications`
- **Purpose**: Student applications to job postings
- **Key Fields**: `id`, `job_id`, `student_id`, `status`, `applied_at`
- **Status Types**: `applied`, `shortlisted`, `rejected`, `selected`

### AI-Powered Student Portal Tables

### 7. `student_resumes`
- **Purpose**: AI-parsed resume data storage
- **Key Fields**: `id`, `student_id`, `raw_text`, `name`, `email`, `phone`
- **AI Features**: Groq-powered text extraction, structured data storage (JSON)
- **Data**: Education, skills, projects, experience, certifications, achievements

### 8. `ai_roadmaps`
- **Purpose**: AI-generated personalized learning roadmaps
- **Key Fields**: `id`, `student_id`, `target_skill`, `target_company`, `duration`
- **AI Features**: DeepSeek R1 via OpenRouter, structured roadmap data (JSON)
- **Data**: Skill breakdown, learning phases, weekly plans, resources, milestones

### 9. `mock_interviews`
- **Purpose**: AI-conducted mock interview sessions
- **Key Fields**: `id`, `student_id`, `interview_type`, `difficulty`, `score`
- **AI Features**: Dynamic question generation, automated scoring, detailed feedback
- **Types**: HR, Technical, DSA, Role-based interviews

### 10. `student_activity_log`
- **Purpose**: Comprehensive activity tracking for analytics
- **Key Fields**: `id`, `student_id`, `activity_type`, `activity_title`, `status`
- **Activities**: Applications, interviews, roadmaps, profile updates, logins

### 11. `student_preferences`
- **Purpose**: Student preferences and notification settings
- **Key Fields**: `id`, `student_id`, `preferred_job_types`, `preferred_locations`
- **Features**: Job preferences, notification settings, privacy controls

### 12. `saved_opportunities`
- **Purpose**: Student bookmarked job opportunities
- **Key Fields**: `id`, `student_id`, `job_id`, `notes`, `saved_at`
- **Features**: Personal notes, easy access to favorite opportunities

### 13. `roadmap_progress`
- **Purpose**: Detailed progress tracking on learning roadmaps
- **Key Fields**: `id`, `roadmap_id`, `student_id`, `phase_number`, `is_completed`
- **Features**: Phase-wise progress, completion percentage, student notes

### 14. `interview_questions_bank`
- **Purpose**: Pre-defined question bank for mock interviews
- **Key Fields**: `id`, `question`, `question_type`, `interview_category`, `difficulty`
- **Features**: Categorized questions, hints, sample answers, evaluation criteria

### Analytics Views

### 15. `student_dashboard_stats` (View)
- **Purpose**: Aggregated statistics for student dashboard
- **Data**: Total opportunities, applications, interviews, roadmaps, profile completeness

## Files Description

### Core Schema Files
- **`create_tables.sql`**: Original MySQL database schema with core tables
- **`update_student_details.sql`**: Updates to student_details table for new features
- **`create_student_portal_tables.sql`**: Complete AI-powered student portal tables

### Setup Scripts
- **`setup_complete_student_portal.py`**: Complete automated setup script
- **`setup_student_portal.py`**: Student portal tables setup only
- **`update_schema.py`**: Schema updates for existing installations

### Migration Files
- **`add_company_fields.sql`**: Company-related field additions
- **`add_company_name_to_jobs.sql`**: Job posting enhancements
- **`create_notifications_table.sql`**: Notification system
- **`modify_job_postings_for_drafts.sql`**: Draft job support

## Setup Instructions

### Quick Setup (Recommended)
```bash
# Run the complete setup script
python setup_complete_student_portal.py
```

### Manual Setup
```bash
# 1. Create base tables (if not already done)
mysql -u your_username -p your_database < create_tables.sql

# 2. Update student_details table
mysql -u your_username -p your_database < update_student_details.sql

# 3. Create student portal tables
mysql -u your_username -p your_database < create_student_portal_tables.sql
```

### For New Installations
```bash
# Connect to MySQL
mysql -u your_username -p

# Create database
CREATE DATABASE nexus;
USE nexus;

# Run complete setup
python setup_complete_student_portal.py
```

## AI-Powered Features

### 1. Resume Management with AI Parsing
- **Technology**: Groq API for text extraction
- **Process**: Upload → Extract → Structure → Edit → Save
- **Storage**: JSON format in `student_resumes` table
- **Features**: Version control, automatic parsing, manual editing

### 2. AI Roadmap Generation
- **Technology**: OpenRouter + DeepSeek R1
- **Process**: Input goals → Generate roadmap → Track progress
- **Storage**: Structured JSON in `ai_roadmaps` table
- **Features**: Personalized learning paths, progress tracking, milestone management

### 3. Mock Interview System
- **Technology**: AI-powered question generation and evaluation
- **Process**: Setup → Conduct → Evaluate → Feedback
- **Storage**: Questions and responses in `mock_interviews` table
- **Features**: Multiple interview types, difficulty levels, detailed feedback

### 4. Analytics and Insights
- **Technology**: Database views and aggregation
- **Features**: Dashboard statistics, activity tracking, progress monitoring
- **Storage**: `student_activity_log` and analytics views

## Key Features

### Security Features
- **Password Hashing**: All passwords stored as hashed values
- **Email Verification**: Built-in email verification system
- **Role-based Access**: Strict role separation with constraints
- **Foreign Key Constraints**: Data integrity enforcement
- **JSON Validation**: Structured data validation for AI features

### Performance Optimizations
- **Indexes**: Strategic indexing on frequently queried fields
- **JSON Storage**: Efficient storage for complex AI-generated data
- **Views**: Pre-computed analytics for dashboard performance
- **Triggers**: Automated profile completeness calculation

### AI Integration Points
- **Groq API**: Resume text extraction and parsing
- **OpenRouter**: AI model access for roadmap generation
- **DeepSeek R1**: Advanced reasoning for personalized learning paths
- **Custom AI**: Mock interview question generation and evaluation

## Database Relationships

```
users (1) ←→ (1) student_details
users (1) ←→ (1) company_details  
users (1) ←→ (1) tnp_details
users (1) ←→ (many) student_resumes
users (1) ←→ (many) ai_roadmaps
users (1) ←→ (many) mock_interviews
users (1) ←→ (many) student_activity_log
users (1) ←→ (1) student_preferences
users (1) ←→ (many) saved_opportunities
ai_roadmaps (1) ←→ (many) roadmap_progress
job_postings (1) ←→ (many) job_applications
job_postings (1) ←→ (many) saved_opportunities
```

## Environment Variables

Required environment variables for full functionality:

```env
# Database
DB_HOST=localhost
DB_PORT=3306
DB_NAME=nexus
DB_USER=your_username
DB_PASSWORD=your_password

# AI Services
GROQ_API_KEY=your_groq_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
DEEPSEEK_MODEL=deepseek-r1

# File Storage
UPLOAD_PATH=/path/to/uploads
MAX_FILE_SIZE=5242880  # 5MB
```

## API Integration Requirements

### Backend Endpoints Needed
```
# Resume Management
POST /api/student/resume/upload
POST /api/student/resume/save
GET  /api/student/resume

# AI Roadmap
POST /api/student/ai/roadmap
GET  /api/student/roadmaps
PATCH /api/student/roadmap/{id}/progress

# Mock Interview
POST /api/student/mock-interview/start
POST /api/student/mock-interview/{id}/respond
POST /api/student/mock-interview/{id}/complete
GET  /api/student/mock-interviews

# Dashboard & Analytics
GET  /api/student/dashboard/stats
GET  /api/student/profile
PUT  /api/student/profile
```

## Migration Strategy

### For Existing Installations
1. **Backup**: Create full database backup
2. **Update**: Run `update_student_details.sql`
3. **Extend**: Run `create_student_portal_tables.sql`
4. **Verify**: Check all tables and relationships
5. **Test**: Verify AI features work correctly

### For New Installations
1. **Setup**: Run `setup_complete_student_portal.py`
2. **Configure**: Set up AI service API keys
3. **Test**: Verify all features work
4. **Deploy**: Configure production environment

## Troubleshooting

### Common Issues
1. **JSON Column Errors**: Ensure MySQL 5.7+ or MariaDB 10.2+
2. **AI Service Errors**: Verify API keys and network connectivity
3. **File Upload Issues**: Check upload directory permissions
4. **Performance Issues**: Monitor JSON column queries and add indexes as needed

### Verification Queries
```sql
-- Check all student portal tables
SHOW TABLES LIKE 'student_%';
SHOW TABLES LIKE 'ai_%';
SHOW TABLES LIKE 'mock_%';

-- Verify student portal features
SELECT COUNT(*) as total_students FROM student_details;
SELECT COUNT(*) as total_resumes FROM student_resumes;
SELECT COUNT(*) as total_roadmaps FROM ai_roadmaps;
SELECT COUNT(*) as total_interviews FROM mock_interviews;

-- Check profile completeness
SELECT 
    AVG(profile_completeness) as avg_completeness,
    COUNT(CASE WHEN profile_completeness >= 80 THEN 1 END) as complete_profiles
FROM student_details;
```

## Support

For issues or questions regarding the database schema:
1. Check the troubleshooting section above
2. Verify your database version compatibility (MySQL 5.7+ required for JSON)
3. Ensure AI service API keys are configured correctly
4. Review the sample queries in the SQL files
5. Check file upload permissions and storage configuration

## Version History

- **v1.0**: Basic user management and job posting system
- **v2.0**: Added AI-powered student portal features
  - Resume management with AI parsing
  - AI roadmap generation
  - Mock interview system
  - Analytics and progress tracking
  - Student preferences and saved opportunities