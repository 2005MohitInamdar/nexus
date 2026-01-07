"""
Script to update job_postings table schema to allow NULL values for drafts
"""
import mysql.connector
from mysql.connector import Error

def update_schema():
    try:
        # Connect to database
        connection = mysql.connector.connect(
            host='localhost',
            database='nexus',
            user='root',
            password=''  # Add your password here if needed
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            print("🔵 Updating job_postings table schema...")
            
            # Modify columns to allow NULL
            sql_commands = [
                "ALTER TABLE job_postings MODIFY COLUMN description TEXT NULL",
                "ALTER TABLE job_postings MODIFY COLUMN location VARCHAR(255) NULL",
                "ALTER TABLE job_postings MODIFY COLUMN deadline DATE NULL"
            ]
            
            for sql in sql_commands:
                print(f"🔵 Executing: {sql}")
                cursor.execute(sql)
                print(f"✅ Success!")
            
            connection.commit()
            print("\n✅ Database schema updated successfully!")
            print("✅ job_postings table now allows NULL values for drafts")
            
            cursor.close()
            connection.close()
            
    except Error as e:
        print(f"❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("🔧 Updating Database Schema for Draft Jobs")
    print("=" * 60)
    update_schema()
