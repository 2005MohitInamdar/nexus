"""
Database connection and management utilities
"""

import mysql.connector
from mysql.connector import pooling, Error
import logging
from config import Config

class DatabaseManager:
    """Database connection manager with connection pooling"""
    
    def __init__(self):
        self.config = {
            'host': Config.DB_HOST,
            'port': Config.DB_PORT,
            'user': Config.DB_USER,
            'password': Config.DB_PASSWORD,
            'database': Config.DB_NAME,
            'charset': 'utf8mb4',
            'collation': 'utf8mb4_unicode_ci',
            'autocommit': Config.DB_POOL_AUTOCOMMIT,
            'time_zone': '+00:00'
        }
        
        self.pool_config = {
            'pool_name': Config.DB_POOL_NAME,
            'pool_size': Config.DB_POOL_SIZE,
            'pool_reset_session': Config.DB_POOL_RESET_SESSION,
            **self.config
        }
        
        self.connection_pool = None
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize the connection pool"""
        try:
            print("🔵 [DB] Initializing database connection pool...")
            print(f"🔵 [DB] Connecting to: {self.config['host']}:{self.config['port']}/{self.config['database']}")
            print(f"🔵 [DB] User: {self.config['user']}")
            self.connection_pool = pooling.MySQLConnectionPool(**self.pool_config)
            print("✅ [DB] Database connection pool initialized successfully")
            logging.info("Database connection pool initialized successfully")
        except Error as e:
            print(f"❌ [DB] Error creating connection pool: {e}")
            logging.error(f"Error creating connection pool: {e}")
            raise
    
    def get_connection(self):
        """Get a connection from the pool"""
        try:
            if self.connection_pool:
                print("🔵 [DB] Getting connection from pool...")
                connection = self.connection_pool.get_connection()
                print("✅ [DB] Connection obtained from pool")
                return connection
            else:
                # Fallback to direct connection if pool fails
                print("🔵 [DB] Pool not available, creating direct connection...")
                connection = mysql.connector.connect(**self.config)
                print("✅ [DB] Direct connection created")
                return connection
        except Error as e:
            print(f"❌ [DB] Error getting database connection: {e}")
            logging.error(f"Error getting database connection: {e}")
            raise
    
    def test_connection(self):
        """Test database connectivity"""
        try:
            print("🔵 [DB] Testing database connection...")
            connection = self.get_connection()
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()
            connection.close()
            print("✅ [DB] Database connection test successful")
            return result[0] == 1
        except Error as e:
            print(f"❌ [DB] Database connection test failed: {e}")
            logging.error(f"Database connection test failed: {e}")
            return False
    
    def initialize_database(self):
        """Initialize database and create tables if they don't exist"""
        try:
            print("🔵 [DB] Initializing database...")
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # Check if tables exist
            print("🔵 [DB] Checking if tables exist...")
            cursor.execute("SHOW TABLES LIKE 'users'")
            if not cursor.fetchone():
                print("❌ [DB] Tables not found. Please run the SQL schema file first.")
                print("📋 [DB] Execute: mysql -u username -p database_name < database/create_tables.sql")
                logging.info("Tables not found. Please run the SQL schema file first.")
                logging.info("Execute: mysql -u username -p database_name < database/create_tables.sql")
            else:
                print("✅ [DB] Database tables found and ready")
                logging.info("Database tables found and ready")
            
            cursor.close()
            connection.close()
            
        except Error as e:
            print(f"❌ [DB] Error initializing database: {e}")
            logging.error(f"Error initializing database: {e}")
            raise
    
    def execute_query(self, query, params=None, fetch=False):
        """Execute a query with error handling"""
        connection = None
        cursor = None
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            cursor.execute(query, params or ())
            
            if fetch:
                if 'SELECT' in query.upper():
                    return cursor.fetchall()
                else:
                    connection.commit()
                    return cursor.rowcount
            else:
                connection.commit()
                return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
                
        except Error as e:
            if connection:
                connection.rollback()
            logging.error(f"Database query error: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    def execute_transaction(self, queries_with_params):
        """Execute multiple queries in a transaction"""
        connection = None
        cursor = None
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            connection.start_transaction()
            
            results = []
            for query, params in queries_with_params:
                cursor.execute(query, params or ())
                if cursor.lastrowid:
                    results.append(cursor.lastrowid)
                else:
                    results.append(cursor.rowcount)
            
            connection.commit()
            return results
            
        except Error as e:
            if connection:
                connection.rollback()
            logging.error(f"Transaction error: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

# Database utility functions
def get_user_by_email(email, role=None):
    """Get user by email with optional role filter"""
    db = DatabaseManager()
    query = "SELECT * FROM users WHERE email = %s"
    params = [email]
    
    if role:
        query += " AND role = %s"
        params.append(role)
    
    try:
        connection = db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)
        user = cursor.fetchone()
        cursor.close()
        connection.close()
        return user
    except Error as e:
        logging.error(f"Error getting user by email: {e}")
        return None

def get_student_by_prn(prn):
    """Get student by PRN"""
    db = DatabaseManager()
    query = """
        SELECT u.*, s.* FROM users u 
        JOIN student_details s ON u.id = s.user_id 
        WHERE s.prn = %s AND u.role = 'student'
    """
    
    try:
        connection = db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, (prn,))
        student = cursor.fetchone()
        cursor.close()
        connection.close()
        return student
    except Error as e:
        logging.error(f"Error getting student by PRN: {e}")
        return None

def check_email_exists(email):
    """Check if email already exists"""
    user = get_user_by_email(email)
    return user is not None

def check_prn_exists(prn):
    """Check if PRN already exists"""
    student = get_student_by_prn(prn)
    return student is not None

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)