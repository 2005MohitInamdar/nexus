"""
Complete database setup script for Nexus AI
- Updates job_postings table to allow NULL for drafts
- Creates notifications table
"""
import mysql.connector
from mysql.connector import Error
import sys
import os
from dotenv import load_dotenv

load_dotenv()
def get_db_connection():
    """Get database connection"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='nexus',
            user='root',
            password=os.getenv("")  # Password from .env file
        )
        return connection
    except Error as e:
        print(f"❌ Error connecting to database: {e}")
        print("\n💡 If you have a different password:")
        print("   Edit this file and update the password on line 15")
        sys.exit(1)

def update_job_postings_schema(connection):
    """Update job_postings table to allow NULL values for drafts"""
    try:
        cursor = connection.cursor()
        
        print("\n" + "=" * 60)
        print("🔧 STEP 1: Updating job_postings table schema")
        print("=" * 60)
        
        sql_commands = [
            ("description", "ALTER TABLE job_postings MODIFY COLUMN description TEXT NULL"),
            ("location", "ALTER TABLE job_postings MODIFY COLUMN location VARCHAR(255) NULL"),
            ("deadline", "ALTER TABLE job_postings MODIFY COLUMN deadline DATE NULL")
        ]
        
        for field_name, sql in sql_commands:
            try:
                print(f"🔵 Modifying {field_name} to allow NULL...")
                cursor.execute(sql)
                print(f"✅ {field_name} updated successfully!")
            except Error as e:
                if "Duplicate column name" in str(e) or "check that column" in str(e):
                    print(f"⚠️  {field_name} already allows NULL or doesn't need modification")
                else:
                    print(f"❌ Error modifying {field_name}: {e}")
        
        connection.commit()
        print("\n✅ job_postings table schema updated!")
        print("   → Drafts can now be saved with incomplete information")
        
        cursor.close()
        return True
        
    except Error as e:
        print(f"❌ Error updating schema: {e}")
        return False

def create_notifications_table(connection):
    """Create notifications table"""
    try:
        cursor = connection.cursor()
        
        print("\n" + "=" * 60)
        print("🔔 STEP 2: Creating notifications table")
        print("=" * 60)
        
        # Check if table already exists
        cursor.execute("SHOW TABLES LIKE 'notifications'")
        if cursor.fetchone():
            print("⚠️  notifications table already exists, skipping creation")
            cursor.close()
            return True
        
        create_table_sql = """
        CREATE TABLE notifications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            type ENUM('job_posted', 'job_updated', 'new_applicant', 'applicant_shortlisted', 
                     'applicant_rejected', 'deadline_approaching', 'profile_updated', 'system') NOT NULL,
            title VARCHAR(255) NOT NULL,
            message TEXT NOT NULL,
            related_id INT COMMENT 'ID of related entity (job_id, application_id, etc.)',
            related_type VARCHAR(50) COMMENT 'Type of related entity (job, application, etc.)',
            is_read BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
            
            INDEX idx_notifications_user_id (user_id),
            INDEX idx_notifications_is_read (is_read),
            INDEX idx_notifications_created_at (created_at),
            INDEX idx_notifications_type (type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
        
        print("🔵 Creating notifications table...")
        cursor.execute(create_table_sql)
        connection.commit()
        
        print("✅ notifications table created successfully!")
        print("   → Real-time notifications are now enabled")
        
        cursor.close()
        return True
        
    except Error as e:
        print(f"❌ Error creating notifications table: {e}")
        return False

def main():
    """Main setup function"""
    print("\n" + "=" * 60)
    print("🚀 NEXUS AI - Database Setup Script")
    print("=" * 60)
    print("This script will:")
    print("  1. Update job_postings table to allow drafts")
    print("  2. Create notifications table for real-time updates")
    print("=" * 60)
    
    # Get database connection
    print("\n🔵 Connecting to database...")
    connection = get_db_connection()
    
    if connection.is_connected():
        print("✅ Connected to MySQL database: nexus")
        
        # Run updates
        success1 = update_job_postings_schema(connection)
        success2 = create_notifications_table(connection)
        
        # Close connection
        connection.close()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 SETUP SUMMARY")
        print("=" * 60)
        print(f"✅ Job Postings Schema: {'Updated' if success1 else 'Failed'}")
        print(f"✅ Notifications Table: {'Created' if success2 else 'Failed'}")
        print("=" * 60)
        
        if success1 and success2:
            print("\n🎉 Database setup completed successfully!")
            print("\n📝 Next steps:")
            print("   1. Restart your backend server")
            print("   2. Try saving a job as draft")
            print("   3. Check notifications when posting jobs")
        else:
            print("\n⚠️  Some operations failed. Please check the errors above.")
            sys.exit(1)
    else:
        print("❌ Failed to connect to database")
        sys.exit(1)

if __name__ == "__main__":
    main()
