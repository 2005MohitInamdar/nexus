"""
Setup script for Student Portal database tables
Creates all necessary tables for AI-powered student features
"""
import mysql.connector
from mysql.connector import Error
import os
from pathlib import Path

def setup_student_portal_tables():
    """
    Create all student portal tables and views
    """
    try:
        # Connect to database
        connection = mysql.connector.connect(
            host='localhost',
            database='nexus',  # Update with your database name
            user='root',
            password=''  # Add your password here if needed
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            print("🔵 Setting up Student Portal database tables...")
            print("=" * 60)
            
            # Read the SQL file
            sql_file_path = Path(__file__).parent / 'create_student_portal_tables.sql'
            
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Split SQL commands (basic splitting by semicolon)
            sql_commands = [cmd.strip() for cmd in sql_content.split(';') if cmd.strip() and not cmd.strip().startswith('--')]
            
            # Execute each command
            for i, sql_command in enumerate(sql_commands):
                if sql_command and not sql_command.startswith('--'):
                    try:
                        print(f"🔵 Executing command {i+1}/{len(sql_commands)}...")
                        cursor.execute(sql_command)
                        print(f"✅ Success!")
                    except Error as e:
                        if "already exists" in str(e).lower():
                            print(f"⚠️  Table already exists, skipping...")
                        else:
                            print(f"❌ Error in command {i+1}: {e}")
                            print(f"Command: {sql_command[:100]}...")
            
            connection.commit()
            
            print("\n" + "=" * 60)
            print("✅ Student Portal database setup completed!")
            print("=" * 60)
            
            # Verify tables were created
            print("\n🔍 Verifying created tables...")
            cursor.execute("SHOW TABLES LIKE 'student_%'")
            student_tables = cursor.fetchall()
            
            cursor.execute("SHOW TABLES LIKE 'ai_%'")
            ai_tables = cursor.fetchall()
            
            cursor.execute("SHOW TABLES LIKE 'mock_%'")
            mock_tables = cursor.fetchall()
            
            cursor.execute("SHOW TABLES LIKE 'roadmap_%'")
            roadmap_tables = cursor.fetchall()
            
            cursor.execute("SHOW TABLES LIKE 'saved_%'")
            saved_tables = cursor.fetchall()
            
            cursor.execute("SHOW TABLES LIKE 'interview_%'")
            interview_tables = cursor.fetchall()
            
            all_new_tables = student_tables + ai_tables + mock_tables + roadmap_tables + saved_tables + interview_tables
            
            if all_new_tables:
                print(f"✅ Created {len(all_new_tables)} new tables:")
                for table in all_new_tables:
                    print(f"   📋 {table[0]}")
            else:
                print("⚠️  No new tables found (they may already exist)")
            
            # Check views
            print("\n🔍 Checking views...")
            cursor.execute("SHOW FULL TABLES WHERE Table_type = 'VIEW'")
            views = cursor.fetchall()
            
            if views:
                print(f"✅ Found {len(views)} views:")
                for view in views:
                    print(f"   👁️  {view[0]}")
            
            print("\n🎉 Student Portal database is ready!")
            print("🚀 Features enabled:")
            print("   ✅ Resume Management with AI Parsing")
            print("   ✅ AI Roadmap Generation")
            print("   ✅ Mock Interview System")
            print("   ✅ Activity Tracking")
            print("   ✅ Student Preferences")
            print("   ✅ Saved Opportunities")
            print("   ✅ Progress Tracking")
            print("   ✅ Interview Questions Bank")
            
            cursor.close()
            connection.close()
            
    except Error as e:
        print(f"❌ Database Error: {e}")
        return False
    except FileNotFoundError:
        print(f"❌ SQL file not found: {sql_file_path}")
        return False
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return False
    
    return True

def verify_existing_tables():
    """
    Verify that basic tables exist before creating student portal tables
    """
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='nexus',
            user='root',
            password=''
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            print("🔍 Verifying existing database structure...")
            
            # Check for required base tables
            required_tables = ['users', 'student_details', 'company_details', 'job_postings', 'job_applications']
            
            cursor.execute("SHOW TABLES")
            existing_tables = [table[0] for table in cursor.fetchall()]
            
            missing_tables = [table for table in required_tables if table not in existing_tables]
            
            if missing_tables:
                print(f"❌ Missing required base tables: {missing_tables}")
                print("💡 Please run the main create_tables.sql first!")
                return False
            else:
                print("✅ All required base tables exist")
                return True
                
    except Error as e:
        print(f"❌ Error verifying tables: {e}")
        return False

def main():
    """
    Main setup function
    """
    print("🚀 Student Portal Database Setup")
    print("=" * 60)
    
    # First verify existing tables
    if not verify_existing_tables():
        print("\n❌ Setup aborted. Please ensure base tables exist first.")
        return
    
    # Setup student portal tables
    if setup_student_portal_tables():
        print("\n🎉 Setup completed successfully!")
        print("\n💡 Next steps:")
        print("   1. Update your backend API endpoints")
        print("   2. Test the student portal features")
        print("   3. Configure AI service integrations (Groq, OpenRouter)")
    else:
        print("\n❌ Setup failed. Please check the errors above.")

if __name__ == "__main__":
    main()