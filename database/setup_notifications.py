"""
Script to create notifications table
"""
import mysql.connector
from mysql.connector import Error

def create_notifications_table():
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
            
            print("🔵 Creating notifications table...")
            
            # Create notifications table
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS notifications (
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
            
            cursor.execute(create_table_sql)
            connection.commit()
            
            print("✅ Notifications table created successfully!")
            
            cursor.close()
            connection.close()
            
    except Error as e:
        print(f"❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("🔔 Creating Notifications Table")
    print("=" * 60)
    create_notifications_table()
