"""
Complete Student Portal Database Setup
This script sets up all necessary database components for the Student Portal
"""
import mysql.connector
from mysql.connector import Error
import os
from pathlib import Path

class StudentPortalDBSetup:
    def __init__(self, host='localhost', database='nexus', user='root', password=''):
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """Connect to the database"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password
            )
            
            if self.connection.is_connected():
                self.cursor = self.connection.cursor()
                print(f"✅ Connected to database: {self.database}")
                return True
        except Error as e:
            print(f"❌ Database connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the database"""
        if self.cursor:
            self.cursor.close()
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("✅ Database connection closed")
    
    def execute_sql_file(self, filename, description):
        """Execute SQL commands from a file"""
        try:
            sql_file_path = Path(__file__).parent / filename
            
            if not sql_file_path.exists():
                print(f"❌ SQL file not found: {filename}")
                return False
            
            print(f"\n🔵 {description}")
            print("-" * 50)
            
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Split SQL commands by semicolon and filter out comments
            sql_commands = []
            current_command = ""
            in_delimiter = False
            
            for line in sql_content.split('\n'):
                line = line.strip()
                
                # Skip empty lines and comments
                if not line or line.startswith('--'):
                    continue
                
                # Handle DELIMITER statements
                if line.startswith('DELIMITER'):
                    in_delimiter = not in_delimiter
                    continue
                
                current_command += line + " "
                
                # Check for command end
                if not in_delimiter and line.endswith(';'):
                    sql_commands.append(current_command.strip())
                    current_command = ""
                elif in_delimiter and line.endswith('//'):
                    sql_commands.append(current_command.strip())
                    current_command = ""
            
            # Add any remaining command
            if current_command.strip():
                sql_commands.append(current_command.strip())
            
            # Execute commands
            success_count = 0
            for i, sql_command in enumerate(sql_commands):
                if sql_command and not sql_command.startswith('--'):
                    try:
                        # Remove trailing semicolon for execution
                        clean_command = sql_command.rstrip(';')
                        if clean_command:
                            self.cursor.execute(clean_command)
                            success_count += 1
                            print(f"✅ Command {i+1} executed successfully")
                    except Error as e:
                        error_msg = str(e).lower()
                        if any(phrase in error_msg for phrase in ['already exists', 'duplicate']):
                            print(f"⚠️  Command {i+1}: Already exists, skipping...")
                            success_count += 1
                        else:
                            print(f"❌ Command {i+1} failed: {e}")
                            print(f"   SQL: {sql_command[:100]}...")
            
            self.connection.commit()
            print(f"✅ {description} completed: {success_count}/{len(sql_commands)} commands successful")
            return True
            
        except Exception as e:
            print(f"❌ Error executing {filename}: {e}")
            return False
    
    def verify_tables(self):
        """Verify that all required tables exist"""
        print("\n🔍 Verifying database structure...")
        
        # Check base tables
        base_tables = ['users', 'student_details', 'company_details', 'job_postings', 'job_applications']
        
        # Check student portal tables
        student_portal_tables = [
            'student_resumes', 'ai_roadmaps', 'mock_interviews', 
            'student_activity_log', 'student_preferences', 'saved_opportunities',
            'roadmap_progress', 'interview_questions_bank'
        ]
        
        all_tables = base_tables + student_portal_tables
        
        self.cursor.execute("SHOW TABLES")
        existing_tables = [table[0] for table in self.cursor.fetchall()]
        
        print(f"\n📊 Database Status:")
        print(f"   Total tables found: {len(existing_tables)}")
        
        missing_tables = []
        for table in all_tables:
            if table in existing_tables:
                print(f"   ✅ {table}")
            else:
                print(f"   ❌ {table} (MISSING)")
                missing_tables.append(table)
        
        # Check views
        self.cursor.execute("SHOW FULL TABLES WHERE Table_type = 'VIEW'")
        views = self.cursor.fetchall()
        
        if views:
            print(f"\n👁️  Views ({len(views)}):")
            for view in views:
                print(f"   ✅ {view[0]}")
        
        return len(missing_tables) == 0
    
    def check_sample_data(self):
        """Check if sample data exists"""
        print("\n🔍 Checking sample data...")
        
        # Check interview questions bank
        self.cursor.execute("SELECT COUNT(*) FROM interview_questions_bank")
        question_count = self.cursor.fetchone()[0]
        print(f"   📝 Interview questions: {question_count}")
        
        # Check if there are any students
        self.cursor.execute("SELECT COUNT(*) FROM student_details")
        student_count = self.cursor.fetchone()[0]
        print(f"   👨‍🎓 Students: {student_count}")
        
        # Check if there are any job postings
        self.cursor.execute("SELECT COUNT(*) FROM job_postings")
        job_count = self.cursor.fetchone()[0]
        print(f"   💼 Job postings: {job_count}")
    
    def run_complete_setup(self):
        """Run the complete setup process"""
        print("🚀 Student Portal Complete Database Setup")
        print("=" * 60)
        
        if not self.connect():
            return False
        
        try:
            # Step 1: Update existing student_details table
            success1 = self.execute_sql_file(
                'update_student_details.sql',
                'Updating student_details table with new fields'
            )
            
            # Step 2: Create all student portal tables
            success2 = self.execute_sql_file(
                'create_student_portal_tables.sql',
                'Creating Student Portal tables and features'
            )
            
            # Step 3: Verify everything is set up correctly
            if success1 and success2:
                print("\n" + "=" * 60)
                print("🎉 SETUP COMPLETED SUCCESSFULLY!")
                print("=" * 60)
                
                # Verify tables
                all_good = self.verify_tables()
                
                # Check sample data
                self.check_sample_data()
                
                if all_good:
                    print("\n🚀 Student Portal is ready!")
                    print("\n✅ Features enabled:")
                    features = [
                        "Resume Management with AI Parsing (Groq)",
                        "AI Roadmap Generation (OpenRouter + DeepSeek R1)",
                        "Mock Interview System with AI Feedback",
                        "Student Activity Tracking & Analytics",
                        "Student Preferences & Settings",
                        "Saved Opportunities & Bookmarks",
                        "Roadmap Progress Tracking",
                        "Interview Questions Bank",
                        "Automated Profile Completeness Calculation"
                    ]
                    
                    for i, feature in enumerate(features, 1):
                        print(f"   {i:2d}. {feature}")
                    
                    print("\n💡 Next steps:")
                    print("   1. Update backend API endpoints to use new tables")
                    print("   2. Configure AI service integrations:")
                    print("      - Groq API for resume parsing")
                    print("      - OpenRouter API for roadmap generation")
                    print("      - AI models for mock interviews")
                    print("   3. Test all student portal features")
                    print("   4. Set up proper backup procedures")
                    
                    return True
                else:
                    print("\n⚠️  Some tables are missing. Please check the errors above.")
                    return False
            else:
                print("\n❌ Setup failed. Please check the errors above.")
                return False
                
        finally:
            self.disconnect()

def main():
    """Main function"""
    print("Student Portal Database Setup")
    print("This will set up all database components for the AI-powered Student Portal")
    print()
    
    # You can modify these connection parameters
    setup = StudentPortalDBSetup(
        host='localhost',
        database='nexus',  # Change this to your database name
        user='root',       # Change this to your database user
        password=''        # Add your database password here
    )
    
    success = setup.run_complete_setup()
    
    if success:
        print("\n🎉 All done! Your Student Portal database is ready.")
    else:
        print("\n❌ Setup incomplete. Please resolve the issues above.")

if __name__ == "__main__":
    main()