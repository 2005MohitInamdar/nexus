#!/usr/bin/env python3
"""
Student Placement Portal Backend
Entry point for running the Flask application
"""

import os
import sys
from dotenv import load_dotenv

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables from .env file
load_dotenv()

from app import app, db_manager

def create_app():
    """Application factory"""
    return app

def init_database():
    """Initialize database and check connection"""
    try:
        print("🔍 Checking database connection...")
        if db_manager.test_connection():
            print("✅ Database connection successful!")
        else:
            print("❌ Database connection failed!")
            return False
        
        print("🔍 Initializing database...")
        db_manager.initialize_database()
        print("✅ Database initialization complete!")
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        print("\n📋 Setup Instructions:")
        print("1. Make sure MySQL is running")
        print("2. Create the database: CREATE DATABASE student_placement_portal;")
        print("3. Run the schema: mysql -u username -p student_placement_portal < database/create_tables.sql")
        print("4. Update your .env file with correct database credentials")
        return False

if __name__ == '__main__':
    print("🚀 Starting Student Placement Portal Backend...")
    print("=" * 50)
    
    # Initialize database
    if not init_database():
        sys.exit(1)
    
    # Get configuration
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    
    print(f"🌐 Server starting on http://{host}:{port}")
    print(f"🔧 Debug mode: {debug}")
    print(f"🗄️  Database: {os.environ.get('DB_NAME', 'student_placement_portal')}")
    print("=" * 50)
    
    # Run the application
    try:
        app.run(
            host=host,
            port=port,
            debug=debug,
            use_reloader=debug
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)