"""
Student Placement Portal - Flask Backend
Main application file with student authentication routes
"""

# Load environment variables FIRST before importing anything else
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import Error
import jwt
from datetime import datetime, timedelta
import time
import os
from functools import wraps
import re
from config import Config
from database import DatabaseManager

# Initialize Flask app
print("🔵 [INIT] Initializing Flask application...")
app = Flask(__name__)
app.config.from_object(Config)
print("✅ [INIT] Flask app configured")

# Enable CORS for Angular frontend
print("🔵 [INIT] Setting up CORS...")
CORS(app, origins=['http://localhost:4200', 'http://127.0.0.1:4200'], 
     methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'],
     allow_headers=['Content-Type', 'Authorization'])
print("✅ [INIT] CORS enabled for Angular frontend")

# Initialize database manager
print("🔵 [INIT] Initializing database manager...")
db_manager = DatabaseManager()
print("✅ [INIT] Database manager initialized")

# JWT Secret Key (use environment variable in production)
JWT_SECRET_KEY = app.config['JWT_SECRET_KEY']
print("✅ [INIT] JWT configuration loaded")

# Request logging middleware
@app.before_request
def log_request_info():
    """Log incoming requests"""
    print(f"🌐 [REQUEST] {request.method} {request.path} from {request.remote_addr}")
    try:
        if request.is_json and request.content_length and request.content_length > 0:
            data = request.get_json()
            if data:
                # Don't log passwords
                data_copy = data.copy()
                if 'password' in data_copy:
                    data_copy['password'] = '***'
                if 'confirmPassword' in data_copy:
                    data_copy['confirmPassword'] = '***'
                print(f"🌐 [REQUEST] Body: {data_copy}")
    except Exception as e:
        print(f"🔵 [REQUEST] Could not parse request body: {e}")

@app.after_request
def log_response_info(response):
    """Log response status"""
    print(f"🌐 [RESPONSE] {response.status_code} for {request.method} {request.path}")
    return response

def token_required(f):
    """Decorator to require JWT token for protected routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        print(f"🔵 [TOKEN] Checking token for {request.endpoint}")
        token = request.headers.get('Authorization')
        
        if not token:
            print("❌ [TOKEN] No token provided")
            return jsonify({'error': 'Token is missing'}), 401
        
        try:
            # Remove 'Bearer ' prefix if present
            if token.startswith('Bearer '):
                token = token[7:]
            
            print(f"🔵 [TOKEN] Decoding token...")
            data = jwt.decode(token, JWT_SECRET_KEY, algorithms=['HS256'])
            current_user_id = data['user_id']
            current_user_role = data['role']
            print(f"✅ [TOKEN] Token valid - User ID: {current_user_id}, Role: {current_user_role}")
            
        except jwt.ExpiredSignatureError:
            print("❌ [TOKEN] Token expired")
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError as e:
            print(f"❌ [TOKEN] Invalid token: {e}")
            return jsonify({'error': 'Token is invalid'}), 401
        except Exception as e:
            print(f"❌ [TOKEN] Token decode error: {e}")
            return jsonify({'error': 'Token processing failed'}), 401
        
        # Call the original function with user info as first parameters
        try:
            return f(current_user_id, current_user_role, *args, **kwargs)
        except Exception as e:
            print(f"❌ [TOKEN] Function call error: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    return decorated

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_prn(prn):
    """Validate PRN format (8-12 alphanumeric characters)"""
    pattern = r'^[A-Z0-9]{8,12}$'
    return re.match(pattern, prn.upper()) is not None

def validate_company_id(company_id):
    """Validate Company ID format (8-15 alphanumeric characters)"""
    pattern = r'^[A-Z0-9]{8,15}$'
    return re.match(pattern, company_id.upper()) is not None

def validate_employee_id(employee_id):
    """Validate Employee ID format (6-15 alphanumeric characters)"""
    pattern = r'^[A-Z0-9]{6,15}$'
    return re.match(pattern, employee_id.upper()) is not None

def validate_access_code(access_code):
    """Validate TNP access code (system-provided code)"""
    # For now, accept any 8+ character code. In production, this should check against a database of valid codes
    return len(access_code) >= 8

def validate_password_strength(password):
    """Validate password strength"""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, "Password is valid"

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    print("🔵 [HEALTH] Health check request received")
    try:
        # Test database connection
        if db_manager.test_connection():
            print("✅ [HEALTH] Database connection is healthy")
            db_status = "connected"
        else:
            print("❌ [HEALTH] Database connection failed")
            db_status = "disconnected"
        
        response = {
            'status': 'healthy',
            'message': 'Student Placement Portal API is running',
            'database': db_status,
            'timestamp': datetime.utcnow().isoformat()
        }
        print(f"✅ [HEALTH] Health check successful: {response}")
        return jsonify(response), 200
    except Exception as e:
        print(f"❌ [HEALTH] Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'message': 'Health check failed',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@app.route('/api/student/signup', methods=['POST'])
def student_signup():
    """Student registration endpoint"""
    print("🔵 [SIGNUP] Student signup request received")
    try:
        data = request.get_json()
        print(f"🔵 [SIGNUP] Request data: {data}")
        
        # Validate required fields
        required_fields = ['fullName', 'prn', 'email', 'password', 'confirmPassword']
        for field in required_fields:
            if not data.get(field):
                print(f"❌ [SIGNUP] Missing required field: {field}")
                return jsonify({'error': f'{field} is required'}), 400
        
        # Extract data
        full_name = data['fullName'].strip()
        prn = data['prn'].strip().upper()
        email = data['email'].strip().lower()
        password = data['password']
        confirm_password = data['confirmPassword']
        
        print(f"🔵 [SIGNUP] Processing signup for: {email}, PRN: {prn}")
        
        # Validate data
        if not validate_email(email):
            print(f"❌ [SIGNUP] Invalid email format: {email}")
            return jsonify({'error': 'Invalid email format'}), 400
        
        if not validate_prn(prn):
            print(f"❌ [SIGNUP] Invalid PRN format: {prn}")
            return jsonify({'error': 'PRN must be 8-12 alphanumeric characters'}), 400
        
        if password != confirm_password:
            print("❌ [SIGNUP] Passwords do not match")
            return jsonify({'error': 'Passwords do not match'}), 400
        
        is_valid, password_message = validate_password_strength(password)
        if not is_valid:
            print(f"❌ [SIGNUP] Password validation failed: {password_message}")
            return jsonify({'error': password_message}), 400
        
        print("✅ [SIGNUP] All validations passed")
        
        # Hash password first
        print("🔵 [SIGNUP] Hashing password...")
        hashed_password = generate_password_hash(password)
        print("✅ [SIGNUP] Password hashed successfully")
        
        # Check if user already exists (separate connection for checks)
        print("🔵 [SIGNUP] Checking for existing email and PRN...")
        check_connection = db_manager.get_connection()
        check_cursor = check_connection.cursor(dictionary=True)
        
        try:
            # Check email
            print(f"🔵 [SIGNUP] Checking if email exists: {email}")
            check_cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] Email already exists: {email}")
                return jsonify({'error': 'Email already registered'}), 409
            
            # Check PRN
            print(f"🔵 [SIGNUP] Checking if PRN exists: {prn}")
            check_cursor.execute("SELECT id FROM student_details WHERE prn = %s", (prn,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] PRN already exists: {prn}")
                return jsonify({'error': 'PRN already registered'}), 409
            
            print("✅ [SIGNUP] Email and PRN are unique")
            
        finally:
            check_cursor.close()
            check_connection.close()
        
        # Use transaction method from database manager
        print("🔵 [SIGNUP] Executing transaction...")
        now = datetime.utcnow()
        
        user_query = """
            INSERT INTO users (role, email, password, created_at, updated_at) 
            VALUES (%s, %s, %s, %s, %s)
        """
        
        try:
            # Execute the user insert first to get the user_id
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            connection.autocommit = False
            
            print("🔵 [SIGNUP] Starting transaction...")
            connection.start_transaction()
            
            # Insert user
            print("🔵 [SIGNUP] Inserting into users table...")
            cursor.execute(user_query, ('student', email, hashed_password, now, now))
            user_id = cursor.lastrowid
            print(f"✅ [SIGNUP] User created with ID: {user_id}")
            
            # Insert student details
            print("🔵 [SIGNUP] Inserting into student_details table...")
            student_query = """
                INSERT INTO student_details (user_id, full_name, prn, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(student_query, (user_id, full_name, prn, now, now))
            print("✅ [SIGNUP] Student details saved successfully")
            
            # Commit transaction
            print("🔵 [SIGNUP] Committing transaction...")
            connection.commit()
            print("✅ [SIGNUP] Transaction committed successfully")
            
            print(f"🎉 [SIGNUP] Student account created successfully! User ID: {user_id}, Email: {email}")
            return jsonify({
                'message': 'Student account created successfully',
                'user_id': user_id,
                'email': email,
                'prn': prn
            }), 201
            
        except Error as e:
            print(f"❌ [SIGNUP] Database error during transaction: {e}")
            try:
                if connection:
                    connection.rollback()
                    print("🔄 [SIGNUP] Transaction rolled back")
            except Error as rollback_error:
                print(f"❌ [SIGNUP] Error during rollback: {rollback_error}")
            app.logger.error(f"Database error during student signup: {e}")
            return jsonify({'error': 'Failed to create account. Please try again.'}), 500
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
                print("🔵 [SIGNUP] Transaction cursor closed")
            if 'connection' in locals() and connection:
                connection.close()
                print("🔵 [SIGNUP] Transaction connection closed")
        
    except Error as e:
        print(f"❌ [SIGNUP] Database connection error: {e}")
        app.logger.error(f"Database connection error: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [SIGNUP] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during student signup: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/student/login', methods=['POST'])
def student_login():
    """Student login endpoint"""
    print("🔵 [LOGIN] Student login request received")
    try:
        data = request.get_json()
        print(f"🔵 [LOGIN] Request data: {data}")
        
        # Validate required fields
        if not data.get('email') and not data.get('prn'):
            print("❌ [LOGIN] Neither email nor PRN provided")
            return jsonify({'error': 'Email or PRN is required'}), 400
        
        if not data.get('password'):
            print("❌ [LOGIN] Password not provided")
            return jsonify({'error': 'Password is required'}), 400
        
        # Extract data
        email = data.get('email', '').strip().lower() if data.get('email') else None
        prn = data.get('prn', '').strip().upper() if data.get('prn') else None
        password = data['password']
        remember_me = data.get('rememberMe', False)
        
        print(f"🔵 [LOGIN] Login attempt - Email: {email}, PRN: {prn}, Remember: {remember_me}")
        
        # Get database connection
        print("🔵 [LOGIN] Connecting to database...")
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        print("✅ [LOGIN] Database connection successful")
        
        # Find user by email or PRN
        if email:
            print(f"🔵 [LOGIN] Searching user by email: {email}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       s.full_name, s.prn, s.department, s.year, s.semester
                FROM users u
                JOIN student_details s ON u.id = s.user_id
                WHERE u.email = %s AND u.role = 'student'
            """
            cursor.execute(query, (email,))
        else:
            print(f"🔵 [LOGIN] Searching user by PRN: {prn}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       s.full_name, s.prn, s.department, s.year, s.semester
                FROM users u
                JOIN student_details s ON u.id = s.user_id
                WHERE s.prn = %s AND u.role = 'student'
            """
            cursor.execute(query, (prn,))
        
        user = cursor.fetchone()
        
        if not user:
            print("❌ [LOGIN] User not found in database")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print(f"✅ [LOGIN] User found: {user['email']} (ID: {user['id']})")
        
        # Check if account is active
        if not user['is_active']:
            print(f"❌ [LOGIN] Account is deactivated for user: {user['email']}")
            return jsonify({'error': 'Account is deactivated. Please contact support.'}), 401
        
        print("✅ [LOGIN] Account is active")
        
        # Verify password
        print("🔵 [LOGIN] Verifying password...")
        if not check_password_hash(user['password'], password):
            print("❌ [LOGIN] Password verification failed")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print("✅ [LOGIN] Password verified successfully")
        
        # Generate JWT token
        print("🔵 [LOGIN] Generating JWT token...")
        token_expiry = timedelta(days=30 if remember_me else 1)
        token_payload = {
            'user_id': user['id'],
            'role': 'student',
            'email': user['email'],
            'exp': datetime.utcnow() + token_expiry
        }
        
        token = jwt.encode(token_payload, JWT_SECRET_KEY, algorithm='HS256')
        print(f"✅ [LOGIN] JWT token generated (expires in {'30 days' if remember_me else '1 day'})")
        
        # Return success response
        print(f"🎉 [LOGIN] Login successful for user: {user['email']} (ID: {user['id']})")
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'role': 'student',
                'profile': {
                    'full_name': user['full_name'],
                    'prn': user['prn'],
                    'department': user['department'],
                    'year': user['year'],
                    'semester': user['semester']
                }
            }
        }), 200
        
    except Error as e:
        print(f"❌ [LOGIN] Database error: {e}")
        app.logger.error(f"Database error during student login: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [LOGIN] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during student login: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
            print("🔵 [LOGIN] Database cursor closed")
        if 'connection' in locals():
            connection.close()
            print("🔵 [LOGIN] Database connection closed")

@app.route('/api/company/login', methods=['POST'])
def company_login():
    """Company login endpoint"""
    print("🔵 [LOGIN] Company login request received")
    try:
        data = request.get_json()
        print(f"🔵 [LOGIN] Request data: {data}")
        
        # Validate required fields
        if not data.get('email') and not data.get('companyId'):
            print("❌ [LOGIN] Neither email nor company ID provided")
            return jsonify({'error': 'Email or Company ID is required'}), 400
        
        if not data.get('password'):
            print("❌ [LOGIN] Password not provided")
            return jsonify({'error': 'Password is required'}), 400
        
        # Extract data
        email = data.get('email', '').strip().lower() if data.get('email') else None
        company_id = data.get('companyId', '').strip().upper() if data.get('companyId') else None
        password = data['password']
        remember_me = data.get('rememberMe', False)
        
        print(f"🔵 [LOGIN] Login attempt - Email: {email}, Company ID: {company_id}, Remember: {remember_me}")
        
        # Get database connection
        print("🔵 [LOGIN] Connecting to database...")
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        print("✅ [LOGIN] Database connection successful")
        
        # Find user by email or company ID
        if email:
            print(f"🔵 [LOGIN] Searching company by email: {email}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       c.company_name, c.company_id, c.contact_person_name, 
                       c.contact_person_phone, c.contact_person_email, c.industry,
                       c.website, c.company_size, c.headquarters_location, 
                       c.company_description, c.logo_url, c.is_verified
                FROM users u
                JOIN company_details c ON u.id = c.user_id
                WHERE u.email = %s AND u.role = 'company'
            """
            cursor.execute(query, (email,))
        else:
            print(f"🔵 [LOGIN] Searching company by Company ID: {company_id}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       c.company_name, c.company_id, c.contact_person_name, 
                       c.contact_person_phone, c.contact_person_email, c.industry,
                       c.website, c.company_size, c.headquarters_location, 
                       c.company_description, c.logo_url, c.is_verified
                FROM users u
                JOIN company_details c ON u.id = c.user_id
                WHERE c.company_id = %s AND u.role = 'company'
            """
            cursor.execute(query, (company_id,))
        
        user = cursor.fetchone()
        
        if not user:
            print("❌ [LOGIN] Company not found in database")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print(f"✅ [LOGIN] Company found: {user['company_name']} (ID: {user['id']})")
        
        # Check if account is active
        if not user['is_active']:
            print(f"❌ [LOGIN] Account is deactivated for company: {user['company_name']}")
            return jsonify({'error': 'Account is deactivated. Please contact support.'}), 401
        
        print("✅ [LOGIN] Account is active")
        
        # Verify password
        print("🔵 [LOGIN] Verifying password...")
        if not check_password_hash(user['password'], password):
            print("❌ [LOGIN] Password verification failed")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print("✅ [LOGIN] Password verified successfully")
        
        # Generate JWT token
        print("🔵 [LOGIN] Generating JWT token...")
        token_expiry = timedelta(days=30 if remember_me else 1)
        token_payload = {
            'user_id': user['id'],
            'role': 'company',
            'email': user['email'],
            'exp': datetime.utcnow() + token_expiry
        }
        
        token = jwt.encode(token_payload, JWT_SECRET_KEY, algorithm='HS256')
        print(f"✅ [LOGIN] JWT token generated (expires in {'30 days' if remember_me else '1 day'})")
        
        # Return success response
        print(f"🎉 [LOGIN] Login successful for company: {user['company_name']} (ID: {user['id']})")
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'role': 'company',
                'profile': {
                    'company_name': user['company_name'],
                    'company_id': user['company_id'],
                    'contact_person_name': user['contact_person_name'],
                    'contact_person_phone': user['contact_person_phone'],
                    'contact_person_email': user['contact_person_email'],
                    'industry': user['industry'],
                    'website': user['website'],
                    'company_size': user['company_size'],
                    'headquarters_location': user['headquarters_location'],
                    'company_description': user['company_description'],
                    'logo_url': user['logo_url'],
                    'is_verified': user['is_verified']
                }
            }
        }), 200
        
    except Error as e:
        print(f"❌ [LOGIN] Database error: {e}")
        app.logger.error(f"Database error during company login: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [LOGIN] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during company login: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
            print("🔵 [LOGIN] Database cursor closed")
        if 'connection' in locals():
            connection.close()
            print("🔵 [LOGIN] Database connection closed")

@app.route('/api/company/signup', methods=['POST'])
def company_signup():
    """Company registration endpoint"""
    print("🔵 [SIGNUP] Company signup request received")
    try:
        data = request.get_json()
        print(f"🔵 [SIGNUP] Request data: {data}")
        
        # Validate required fields
        required_fields = ['companyName', 'companyId', 'email', 'password', 'confirmPassword', 'industry', 'contactPersonName']
        for field in required_fields:
            if not data.get(field):
                print(f"❌ [SIGNUP] Missing required field: {field}")
                return jsonify({'error': f'{field} is required'}), 400
        
        # Extract data
        company_name = data['companyName'].strip()
        company_id = data['companyId'].strip().upper()
        email = data['email'].strip().lower()
        password = data['password']
        confirm_password = data['confirmPassword']
        industry = data['industry'].strip()
        contact_person_name = data['contactPersonName'].strip()
        contact_person_phone = data.get('contactPersonPhone', '').strip() if data.get('contactPersonPhone') else None
        company_website = data.get('companyWebsite', '').strip() if data.get('companyWebsite') else None
        
        print(f"🔵 [SIGNUP] Processing signup for: {company_name}, Email: {email}, Company ID: {company_id}")
        
        # Validate data
        if not validate_email(email):
            print(f"❌ [SIGNUP] Invalid email format: {email}")
            return jsonify({'error': 'Invalid email format'}), 400
        
        if not validate_company_id(company_id):
            print(f"❌ [SIGNUP] Invalid company ID format: {company_id}")
            return jsonify({'error': 'Company ID must be 8-15 alphanumeric characters'}), 400
        
        if password != confirm_password:
            print("❌ [SIGNUP] Passwords do not match")
            return jsonify({'error': 'Passwords do not match'}), 400
        
        is_valid, password_message = validate_password_strength(password)
        if not is_valid:
            print(f"❌ [SIGNUP] Password validation failed: {password_message}")
            return jsonify({'error': password_message}), 400
        
        print("✅ [SIGNUP] All validations passed")
        
        # Hash password first
        print("🔵 [SIGNUP] Hashing password...")
        hashed_password = generate_password_hash(password)
        print("✅ [SIGNUP] Password hashed successfully")
        
        # Check if company already exists (separate connection for checks)
        print("🔵 [SIGNUP] Checking for existing email and company ID...")
        check_connection = db_manager.get_connection()
        check_cursor = check_connection.cursor(dictionary=True)
        
        try:
            # Check email
            print(f"🔵 [SIGNUP] Checking if email exists: {email}")
            check_cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] Email already exists: {email}")
                return jsonify({'error': 'Email already registered'}), 409
            
            # Check company ID
            print(f"🔵 [SIGNUP] Checking if company ID exists: {company_id}")
            check_cursor.execute("SELECT id FROM company_details WHERE company_id = %s", (company_id,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] Company ID already exists: {company_id}")
                return jsonify({'error': 'Company ID already registered'}), 409
            
            print("✅ [SIGNUP] Email and Company ID are unique")
            
        finally:
            check_cursor.close()
            check_connection.close()
        
        # Execute transaction
        print("🔵 [SIGNUP] Executing transaction...")
        now = datetime.utcnow()
        
        try:
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            connection.autocommit = False
            
            print("🔵 [SIGNUP] Starting transaction...")
            connection.start_transaction()
            
            # Insert user
            print("🔵 [SIGNUP] Inserting into users table...")
            user_query = """
                INSERT INTO users (role, email, password, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(user_query, ('company', email, hashed_password, now, now))
            user_id = cursor.lastrowid
            print(f"✅ [SIGNUP] User created with ID: {user_id}")
            
            # Insert company details
            print("🔵 [SIGNUP] Inserting into company_details table...")
            company_query = """
                INSERT INTO company_details (
                    user_id, company_name, company_id, contact_person_name, 
                    contact_person_phone, contact_person_email, industry, 
                    website, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(company_query, (
                user_id, company_name, company_id, contact_person_name,
                contact_person_phone, email, industry, company_website, now, now
            ))
            print("✅ [SIGNUP] Company details saved successfully")
            
            # Commit transaction
            print("🔵 [SIGNUP] Committing transaction...")
            connection.commit()
            print("✅ [SIGNUP] Transaction committed successfully")
            
            print(f"🎉 [SIGNUP] Company account created successfully! User ID: {user_id}, Company: {company_name}")
            return jsonify({
                'message': 'Company account created successfully',
                'user_id': user_id,
                'email': email,
                'company_id': company_id,
                'company_name': company_name
            }), 201
            
        except Error as e:
            print(f"❌ [SIGNUP] Database error during transaction: {e}")
            try:
                if connection:
                    connection.rollback()
                    print("🔄 [SIGNUP] Transaction rolled back")
            except Error as rollback_error:
                print(f"❌ [SIGNUP] Error during rollback: {rollback_error}")
            app.logger.error(f"Database error during company signup: {e}")
            return jsonify({'error': 'Failed to create account. Please try again.'}), 500
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
                print("🔵 [SIGNUP] Transaction cursor closed")
            if 'connection' in locals() and connection:
                connection.close()
                print("🔵 [SIGNUP] Transaction connection closed")
        
    except Error as e:
        print(f"❌ [SIGNUP] Database connection error: {e}")
        app.logger.error(f"Database connection error: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [SIGNUP] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during company signup: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/test/create-company', methods=['POST'])
def create_test_company():
    """Create a test company for testing login functionality"""
    print("🔵 [TEST] Creating test company...")
    try:
        # Test company data
        company_name = "Test Tech Solutions"
        company_id = "TEST12345"
        email = "test@company.com"
        password = "password123"
        industry = "Information Technology"
        contact_person_name = "John Doe"
        
        # Hash password
        hashed_password = generate_password_hash(password)
        
        # Check if company already exists
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            connection.close()
            return jsonify({'message': 'Test company already exists', 'email': email, 'password': password}), 200
        
        # Create company
        connection.autocommit = False
        connection.start_transaction()
        
        now = datetime.utcnow()
        
        # Insert user
        user_query = """
            INSERT INTO users (role, email, password, created_at, updated_at) 
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(user_query, ('company', email, hashed_password, now, now))
        user_id = cursor.lastrowid
        
        # Insert company details
        company_query = """
            INSERT INTO company_details (
                user_id, company_name, company_id, contact_person_name, 
                contact_person_email, industry, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(company_query, (
            user_id, company_name, company_id, contact_person_name,
            email, industry, now, now
        ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [TEST] Test company created successfully!")
        return jsonify({
            'message': 'Test company created successfully',
            'email': email,
            'password': password,
            'company_id': company_id,
            'company_name': company_name
        }), 201
        
    except Exception as e:
        print(f"❌ [TEST] Error creating test company: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test/create-tnp', methods=['POST'])
def create_test_tnp():
    """Create a test TNP user for testing login functionality"""
    print("🔵 [TEST] Creating test TNP user...")
    try:
        # Test TNP data
        full_name = "Dr. Jane Smith"
        employee_id = "TNP001"
        email = "tnp@college.edu"
        password = "password123"
        department = "Training & Placement Cell"
        designation = "Training & Placement Officer"
        access_code = "TNP_ACCESS_2024"
        
        # Hash password
        hashed_password = generate_password_hash(password)
        
        # Check if TNP already exists
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            connection.close()
            return jsonify({'message': 'Test TNP user already exists', 'email': email, 'password': password}), 200
        
        # Create TNP user
        connection.autocommit = False
        connection.start_transaction()
        
        now = datetime.utcnow()
        
        # Insert user
        user_query = """
            INSERT INTO users (role, email, password, created_at, updated_at) 
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(user_query, ('tnp', email, hashed_password, now, now))
        user_id = cursor.lastrowid
        
        # Insert TNP details
        tnp_query = """
            INSERT INTO tnp_details (
                user_id, full_name, employee_id, department, designation, 
                access_code, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(tnp_query, (
            user_id, full_name, employee_id, department, designation,
            access_code, now, now
        ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [TEST] Test TNP user created successfully!")
        return jsonify({
            'message': 'Test TNP user created successfully',
            'email': email,
            'password': password,
            'employee_id': employee_id,
            'full_name': full_name,
            'access_code': access_code
        }), 201
        
    except Exception as e:
        print(f"❌ [TEST] Error creating test TNP user: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test/create-all-users', methods=['POST'])
def create_all_test_users():
    """Create test users for all roles (student, company, tnp)"""
    print("🔵 [TEST] Creating all test users...")
    try:
        results = []
        
        # Create test student
        try:
            student_response = create_test_student()
            results.append({"student": "created" if student_response[1] == 201 else "already exists"})
        except:
            results.append({"student": "already exists"})
        
        # Create test company
        try:
            company_response = create_test_company()
            results.append({"company": "created" if company_response[1] == 201 else "already exists"})
        except:
            results.append({"company": "already exists"})
        
        # Create test TNP
        try:
            tnp_response = create_test_tnp()
            results.append({"tnp": "created" if tnp_response[1] == 201 else "already exists"})
        except:
            results.append({"tnp": "already exists"})
        
        return jsonify({
            'message': 'Test users setup complete',
            'results': results,
            'test_credentials': {
                'student': {
                    'email': 'student@college.edu',
                    'prn': 'STU12345',
                    'password': 'password123'
                },
                'company': {
                    'email': 'test@company.com',
                    'company_id': 'TEST12345',
                    'password': 'password123'
                },
                'tnp': {
                    'email': 'tnp@college.edu',
                    'employee_id': 'TNP001',
                    'password': 'password123',
                    'access_code': 'TNP_ACCESS_2024'
                }
            }
        }), 200
        
    except Exception as e:
        print(f"❌ [TEST] Error creating test users: {e}")
        return jsonify({'error': str(e)}), 500

def create_test_student():
    """Helper function to create test student"""
    # Student test data
    full_name = "John Doe"
    prn = "STU12345"
    email = "student@college.edu"
    password = "password123"
    
    # Hash password
    hashed_password = generate_password_hash(password)
    
    # Check if student already exists
    connection = db_manager.get_connection()
    cursor = connection.cursor(dictionary=True)
    
    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
    if cursor.fetchone():
        cursor.close()
        connection.close()
        return jsonify({'message': 'Test student already exists'}), 200
    
    # Create student
    connection.autocommit = False
    connection.start_transaction()
    
    now = datetime.utcnow()
    
    # Insert user
    user_query = """
        INSERT INTO users (role, email, password, created_at, updated_at) 
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(user_query, ('student', email, hashed_password, now, now))
    user_id = cursor.lastrowid
    
    # Insert student details
    student_query = """
        INSERT INTO student_details (user_id, full_name, prn, created_at, updated_at) 
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(student_query, (user_id, full_name, prn, now, now))
    
    connection.commit()
    cursor.close()
    connection.close()
    
    return jsonify({'message': 'Test student created successfully'}), 201

@app.route('/api/test/create-sample-jobs', methods=['POST'])
def create_sample_jobs():
    """Create sample job postings for testing"""
    print("🔵 [TEST] Creating sample job postings...")
    try:
        # Get a company user ID
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("SELECT id FROM users WHERE role = 'company' LIMIT 1")
        company = cursor.fetchone()
        
        if not company:
            return jsonify({'error': 'No company found. Create a company first.'}), 400
        
        company_id = company['id']
        
        # Sample job data
        sample_jobs = [
            {
                'title': 'Software Developer Intern',
                'description': 'Join our development team as an intern and work on exciting projects.',
                'location': 'Mumbai, India',
                'job_type': 'internship',
                'ctc_stipend': 25000,
                'eligible_departments': ['Computer Science', 'Information Technology'],
                'minimum_cgpa': 7.5,
                'passing_year': 2024,
                'required_skills': ['Python', 'JavaScript', 'React'],
                'backlogs_allowed': False,
                'selection_rounds': ['Online Test', 'Technical Interview', 'HR Interview'],
                'deadline': '2024-12-31',
                'status': 'active'
            },
            {
                'title': 'Full Stack Developer',
                'description': 'Looking for experienced full stack developers to join our team.',
                'location': 'Bangalore, India',
                'job_type': 'full-time',
                'ctc_stipend': 800000,
                'eligible_departments': ['Computer Science', 'Information Technology', 'Electronics'],
                'minimum_cgpa': 8.0,
                'passing_year': 2024,
                'required_skills': ['Node.js', 'Angular', 'MongoDB', 'AWS'],
                'backlogs_allowed': True,
                'selection_rounds': ['Coding Test', 'System Design', 'Technical Interview'],
                'deadline': '2025-01-15',
                'status': 'active'
            }
        ]
        
        import json
        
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
                json.dumps(job_data['eligible_departments']),
                job_data['minimum_cgpa'],
                job_data['passing_year'],
                json.dumps(job_data['required_skills']),
                job_data['backlogs_allowed'],
                json.dumps(job_data['selection_rounds']),
                job_data['deadline'],
                job_data['status']
            ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [TEST] Sample job postings created successfully!")
        return jsonify({
            'message': 'Sample job postings created successfully',
            'jobs_created': len(sample_jobs)
        }), 201
        
    except Exception as e:
        print(f"❌ [TEST] Error creating sample jobs: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/tnp/login', methods=['POST'])
def tnp_login():
    """TNP (Training & Placement) login endpoint"""
    print("🔵 [LOGIN] TNP login request received")
    try:
        data = request.get_json()
        print(f"🔵 [LOGIN] Request data: {data}")
        
        # Validate required fields
        if not data.get('email') and not data.get('employeeId'):
            print("❌ [LOGIN] Neither email nor employee ID provided")
            return jsonify({'error': 'Email or Employee ID is required'}), 400
        
        if not data.get('password'):
            print("❌ [LOGIN] Password not provided")
            return jsonify({'error': 'Password is required'}), 400
        
        # Extract data
        email = data.get('email', '').strip().lower() if data.get('email') else None
        employee_id = data.get('employeeId', '').strip().upper() if data.get('employeeId') else None
        password = data['password']
        remember_me = data.get('rememberMe', False)
        
        print(f"🔵 [LOGIN] Login attempt - Email: {email}, Employee ID: {employee_id}, Remember: {remember_me}")
        
        # Get database connection
        print("🔵 [LOGIN] Connecting to database...")
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        print("✅ [LOGIN] Database connection successful")
        
        # Find user by email or employee ID
        if email:
            print(f"🔵 [LOGIN] Searching TNP by email: {email}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       t.full_name, t.employee_id, t.department, t.designation, 
                       t.phone, t.office_location, t.permissions, t.is_super_admin
                FROM users u
                JOIN tnp_details t ON u.id = t.user_id
                WHERE u.email = %s AND u.role = 'tnp'
            """
            cursor.execute(query, (email,))
        else:
            print(f"🔵 [LOGIN] Searching TNP by Employee ID: {employee_id}")
            query = """
                SELECT u.id, u.email, u.password, u.is_active, u.email_verified,
                       t.full_name, t.employee_id, t.department, t.designation, 
                       t.phone, t.office_location, t.permissions, t.is_super_admin
                FROM users u
                JOIN tnp_details t ON u.id = t.user_id
                WHERE t.employee_id = %s AND u.role = 'tnp'
            """
            cursor.execute(query, (employee_id,))
        
        user = cursor.fetchone()
        
        if not user:
            print("❌ [LOGIN] TNP user not found in database")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print(f"✅ [LOGIN] TNP user found: {user['full_name']} (ID: {user['id']})")
        
        # Check if account is active
        if not user['is_active']:
            print(f"❌ [LOGIN] Account is deactivated for TNP: {user['full_name']}")
            return jsonify({'error': 'Account is deactivated. Please contact administrator.'}), 401
        
        print("✅ [LOGIN] Account is active")
        
        # Verify password
        print("🔵 [LOGIN] Verifying password...")
        if not check_password_hash(user['password'], password):
            print("❌ [LOGIN] Password verification failed")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print("✅ [LOGIN] Password verified successfully")
        
        # Update last login
        print("🔵 [LOGIN] Updating last login timestamp...")
        now = datetime.utcnow()
        cursor.execute("UPDATE tnp_details SET last_login = %s WHERE user_id = %s", (now, user['id']))
        connection.commit()
        
        # Generate JWT token
        print("🔵 [LOGIN] Generating JWT token...")
        token_expiry = timedelta(days=30 if remember_me else 1)
        token_payload = {
            'user_id': user['id'],
            'role': 'tnp',
            'email': user['email'],
            'is_super_admin': user['is_super_admin'],
            'exp': datetime.utcnow() + token_expiry
        }
        
        token = jwt.encode(token_payload, JWT_SECRET_KEY, algorithm='HS256')
        print(f"✅ [LOGIN] JWT token generated (expires in {'30 days' if remember_me else '1 day'})")
        
        # Parse permissions if exists
        permissions = []
        if user['permissions']:
            try:
                import json
                permissions = json.loads(user['permissions'])
            except:
                permissions = []
        
        # Return success response
        print(f"🎉 [LOGIN] Login successful for TNP: {user['full_name']} (ID: {user['id']})")
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': user['id'],
                'email': user['email'],
                'role': 'tnp',
                'profile': {
                    'full_name': user['full_name'],
                    'employee_id': user['employee_id'],
                    'department': user['department'],
                    'designation': user['designation'],
                    'phone': user['phone'],
                    'office_location': user['office_location'],
                    'permissions': permissions,
                    'is_super_admin': user['is_super_admin']
                }
            }
        }), 200
        
    except Error as e:
        print(f"❌ [LOGIN] Database error: {e}")
        app.logger.error(f"Database error during TNP login: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [LOGIN] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during TNP login: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
            print("🔵 [LOGIN] Database cursor closed")
        if 'connection' in locals():
            connection.close()
            print("🔵 [LOGIN] Database connection closed")

@app.route('/api/tnp/signup', methods=['POST'])
def tnp_signup():
    """TNP (Training & Placement) registration endpoint"""
    print("🔵 [SIGNUP] TNP signup request received")
    try:
        data = request.get_json()
        print(f"🔵 [SIGNUP] Request data: {data}")
        
        # Validate required fields
        required_fields = ['fullName', 'employeeId', 'email', 'password', 'confirmPassword', 
                          'department', 'designation', 'accessCode']
        for field in required_fields:
            if not data.get(field):
                print(f"❌ [SIGNUP] Missing required field: {field}")
                return jsonify({'error': f'{field} is required'}), 400
        
        # Extract data
        full_name = data['fullName'].strip()
        employee_id = data['employeeId'].strip().upper()
        email = data['email'].strip().lower()
        password = data['password']
        confirm_password = data['confirmPassword']
        department = data['department'].strip()
        designation = data['designation'].strip()
        access_code = data['accessCode'].strip()
        phone = data.get('phone', '').strip() if data.get('phone') else None
        office_location = data.get('officeLocation', '').strip() if data.get('officeLocation') else None
        
        print(f"🔵 [SIGNUP] Processing signup for: {full_name}, Email: {email}, Employee ID: {employee_id}")
        
        # Validate data
        if not validate_email(email):
            print(f"❌ [SIGNUP] Invalid email format: {email}")
            return jsonify({'error': 'Invalid email format'}), 400
        
        if not validate_employee_id(employee_id):
            print(f"❌ [SIGNUP] Invalid employee ID format: {employee_id}")
            return jsonify({'error': 'Employee ID must be 6-15 alphanumeric characters'}), 400
        
        if password != confirm_password:
            print("❌ [SIGNUP] Passwords do not match")
            return jsonify({'error': 'Passwords do not match'}), 400
        
        is_valid, password_message = validate_password_strength(password)
        if not is_valid:
            print(f"❌ [SIGNUP] Password validation failed: {password_message}")
            return jsonify({'error': password_message}), 400
        
        # Validate access code (this should be a system-generated code)
        if not validate_access_code(access_code):
            print(f"❌ [SIGNUP] Invalid access code: {access_code}")
            return jsonify({'error': 'Invalid access code. Please contact administrator.'}), 400
        
        print("✅ [SIGNUP] All validations passed")
        
        # Hash password first
        print("🔵 [SIGNUP] Hashing password...")
        hashed_password = generate_password_hash(password)
        print("✅ [SIGNUP] Password hashed successfully")
        
        # Check if TNP already exists (separate connection for checks)
        print("🔵 [SIGNUP] Checking for existing email and employee ID...")
        check_connection = db_manager.get_connection()
        check_cursor = check_connection.cursor(dictionary=True)
        
        try:
            # Check email
            print(f"🔵 [SIGNUP] Checking if email exists: {email}")
            check_cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] Email already exists: {email}")
                return jsonify({'error': 'Email already registered'}), 409
            
            # Check employee ID
            print(f"🔵 [SIGNUP] Checking if employee ID exists: {employee_id}")
            check_cursor.execute("SELECT id FROM tnp_details WHERE employee_id = %s", (employee_id,))
            if check_cursor.fetchone():
                print(f"❌ [SIGNUP] Employee ID already exists: {employee_id}")
                return jsonify({'error': 'Employee ID already registered'}), 409
            
            print("✅ [SIGNUP] Email and Employee ID are unique")
            
        finally:
            check_cursor.close()
            check_connection.close()
        
        # Execute transaction
        print("🔵 [SIGNUP] Executing transaction...")
        now = datetime.utcnow()
        
        try:
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            connection.autocommit = False
            
            print("🔵 [SIGNUP] Starting transaction...")
            connection.start_transaction()
            
            # Insert user
            print("🔵 [SIGNUP] Inserting into users table...")
            user_query = """
                INSERT INTO users (role, email, password, created_at, updated_at) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(user_query, ('tnp', email, hashed_password, now, now))
            user_id = cursor.lastrowid
            print(f"✅ [SIGNUP] User created with ID: {user_id}")
            
            # Insert TNP details
            print("🔵 [SIGNUP] Inserting into tnp_details table...")
            tnp_query = """
                INSERT INTO tnp_details (
                    user_id, full_name, employee_id, department, designation, 
                    access_code, phone, office_location, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(tnp_query, (
                user_id, full_name, employee_id, department, designation,
                access_code, phone, office_location, now, now
            ))
            print("✅ [SIGNUP] TNP details saved successfully")
            
            # Commit transaction
            print("🔵 [SIGNUP] Committing transaction...")
            connection.commit()
            print("✅ [SIGNUP] Transaction committed successfully")
            
            print(f"🎉 [SIGNUP] TNP account created successfully! User ID: {user_id}, Name: {full_name}")
            return jsonify({
                'message': 'TNP account created successfully',
                'user_id': user_id,
                'email': email,
                'employee_id': employee_id,
                'full_name': full_name
            }), 201
            
        except Error as e:
            print(f"❌ [SIGNUP] Database error during transaction: {e}")
            try:
                if connection:
                    connection.rollback()
                    print("🔄 [SIGNUP] Transaction rolled back")
            except Error as rollback_error:
                print(f"❌ [SIGNUP] Error during rollback: {rollback_error}")
            app.logger.error(f"Database error during TNP signup: {e}")
            return jsonify({'error': 'Failed to create account. Please try again.'}), 500
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
                print("🔵 [SIGNUP] Transaction cursor closed")
            if 'connection' in locals() and connection:
                connection.close()
                print("🔵 [SIGNUP] Transaction connection closed")
        
    except Error as e:
        print(f"❌ [SIGNUP] Database connection error: {e}")
        app.logger.error(f"Database connection error: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [SIGNUP] Unexpected error: {e}")
        app.logger.error(f"Unexpected error during TNP signup: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/tnp/profile', methods=['GET'])
@token_required
def get_tnp_profile(current_user_id, current_user_role):
    """Get TNP profile (protected route)"""
    try:
        # Ensure user is TNP
        if current_user_role != 'tnp':
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
            SELECT u.id, u.email, u.is_active, u.email_verified, u.created_at,
                   t.full_name, t.employee_id, t.department, t.designation,
                   t.phone, t.office_location, t.permissions, t.is_super_admin,
                   t.last_login
            FROM users u
            JOIN tnp_details t ON u.id = t.user_id
            WHERE u.id = %s AND u.role = 'tnp'
        """
        
        cursor.execute(query, (current_user_id,))
        profile = cursor.fetchone()
        
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        
        # Parse permissions if exists
        permissions = []
        if profile['permissions']:
            try:
                import json
                permissions = json.loads(profile['permissions'])
            except:
                permissions = []
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'user': {
                'id': profile['id'],
                'email': profile['email'],
                'role': 'tnp',
                'is_active': profile['is_active'],
                'email_verified': profile['email_verified'],
                'created_at': profile['created_at'].isoformat() if profile['created_at'] else None,
                'profile': {
                    'full_name': profile['full_name'],
                    'employee_id': profile['employee_id'],
                    'department': profile['department'],
                    'designation': profile['designation'],
                    'phone': profile['phone'],
                    'office_location': profile['office_location'],
                    'permissions': permissions,
                    'is_super_admin': profile['is_super_admin'],
                    'last_login': profile['last_login'].isoformat() if profile['last_login'] else None
                }
            }
        }), 200
        
    except Error as e:
        app.logger.error(f"Database error during TNP profile fetch: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error during TNP profile fetch: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

# Company Dashboard API Endpoints
@app.route('/api/company/dashboard/stats', methods=['GET'])
@token_required
def get_company_dashboard_stats(current_user_id, current_user_role):
    """Get company dashboard statistics"""
    print(f"🔵 [STATS] Dashboard stats request - User ID: {current_user_id}, Role: {current_user_role}")
    try:
        if current_user_role != 'company':
            print(f"❌ [STATS] Access denied - Role: {current_user_role}")
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_postings table exists
        cursor.execute("SHOW TABLES LIKE 'job_postings'")
        if not cursor.fetchone():
            # Tables don't exist yet, return zero stats
            cursor.close()
            connection.close()
            return jsonify({
                'stats': {
                    'active_job_drives': 0,
                    'total_applicants': 0,
                    'shortlisted_students': 0,
                    'upcoming_deadlines': 0
                }
            }), 200
        
        # Get active job drives count
        cursor.execute("""
            SELECT COUNT(*) as count FROM job_postings 
            WHERE company_id = %s AND status = 'active' AND deadline >= CURDATE()
        """, (current_user_id,))
        active_drives = cursor.fetchone()['count'] or 0
        
        # Check if job_applications table exists before querying
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        if cursor.fetchone():
            # Get total applicants count
            cursor.execute("""
                SELECT COUNT(*) as count FROM job_applications ja
                JOIN job_postings jp ON ja.job_id = jp.id
                WHERE jp.company_id = %s
            """, (current_user_id,))
            total_applicants = cursor.fetchone()['count'] or 0
            
            # Get shortlisted students count
            cursor.execute("""
                SELECT COUNT(*) as count FROM job_applications ja
                JOIN job_postings jp ON ja.job_id = jp.id
                WHERE jp.company_id = %s AND ja.status = 'shortlisted'
            """, (current_user_id,))
            shortlisted_students = cursor.fetchone()['count'] or 0
        else:
            total_applicants = 0
            shortlisted_students = 0
        
        # Get upcoming deadlines count (next 7 days)
        cursor.execute("""
            SELECT COUNT(*) as count FROM job_postings 
            WHERE company_id = %s AND status = 'active' 
            AND deadline BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
        """, (current_user_id,))
        upcoming_deadlines = cursor.fetchone()['count'] or 0
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'stats': {
                'active_job_drives': active_drives,
                'total_applicants': total_applicants,
                'shortlisted_students': shortlisted_students,
                'upcoming_deadlines': upcoming_deadlines
            }
        }), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching company dashboard stats: {e}")
        print(f"❌ [STATS] Error: {e}")
        # Return zero stats on error instead of 500
        return jsonify({
            'stats': {
                'active_job_drives': 0,
                'total_applicants': 0,
                'shortlisted_students': 0,
                'upcoming_deadlines': 0
            }
        }), 200

@app.route('/api/company/jobs', methods=['GET'])
@token_required
def get_company_jobs(current_user_id, current_user_role):
    """Get company job postings"""
    print(f"🔵 [JOBS] Company jobs request - User ID: {current_user_id}, Role: {current_user_role}")
    try:
        if current_user_role != 'company':
            print(f"❌ [JOBS] Access denied - Role: {current_user_role}")
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_postings table exists
        cursor.execute("SHOW TABLES LIKE 'job_postings'")
        if not cursor.fetchone():
            # Table doesn't exist yet, return empty jobs list
            cursor.close()
            connection.close()
            return jsonify({'jobs': []}), 200
        
        # Check if job_applications table exists for the LEFT JOIN
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        has_applications_table = cursor.fetchone() is not None
        
        if has_applications_table:
            query = """
                SELECT jp.*, 
                       COUNT(ja.id) as applicants_count
                FROM job_postings jp
                LEFT JOIN job_applications ja ON jp.id = ja.job_id
                WHERE jp.company_id = %s
                GROUP BY jp.id
                ORDER BY jp.created_at DESC
            """
        else:
            query = """
                SELECT jp.*, 0 as applicants_count
                FROM job_postings jp
                WHERE jp.company_id = %s
                ORDER BY jp.created_at DESC
            """
        
        cursor.execute(query, (current_user_id,))
        jobs = cursor.fetchall()
        
        # Format the response
        formatted_jobs = []
        for job in jobs:
            formatted_jobs.append({
                'id': job['id'],
                'title': job['title'],
                'location': job['location'],
                'deadline': job['deadline'].isoformat() if job['deadline'] else None,
                'applicants_count': job['applicants_count'] or 0,
                'status': job['status'],
                'job_type': job['job_type'],
                'created_at': job['created_at'].isoformat() if job['created_at'] else None
            })
        
        cursor.close()
        connection.close()
        
        return jsonify({'jobs': formatted_jobs}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching company jobs: {e}")
        print(f"❌ [JOBS] Error: {e}")
        # Return empty jobs list on error instead of 500
        return jsonify({'jobs': []}), 200

@app.route('/api/company/profile', methods=['GET'])
@token_required
def get_company_profile(current_user_id, current_user_role):
    """Get company profile (protected route)"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
            SELECT u.id, u.email, u.is_active, u.email_verified, u.created_at,
                   c.company_name, c.company_id, c.contact_person_name, 
                   c.contact_person_phone, c.contact_person_email, c.industry,
                   c.website, c.company_size, c.headquarters_location, 
                   c.company_description, c.logo_url, c.is_verified
            FROM users u
            JOIN company_details c ON u.id = c.user_id
            WHERE u.id = %s AND u.role = 'company'
        """
        
        cursor.execute(query, (current_user_id,))
        profile = cursor.fetchone()
        
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'profile': {
                'company_name': profile['company_name'] or '',
                'industry': profile['industry'] or '',
                'description': profile['company_description'] or '',
                'contact_person_name': profile['contact_person_name'] or '',
                'contact_email': profile['contact_person_email'] or '',
                'phone': profile['contact_person_phone'] or '',
                'website': profile['website'] or '',
                'address': profile['headquarters_location'] or '',
                'city': '',  # Not in current schema
                'state': '',  # Not in current schema
                'pincode': '',  # Not in current schema
                'established_year': None,  # Not in current schema
                'employee_count': profile['company_size'] or '',
                'logo_url': profile['logo_url'] or ''
            }
        }), 200
        
    except Error as e:
        app.logger.error(f"Database error during company profile fetch: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error during company profile fetch: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/company/job/create', methods=['POST'])
@token_required
def create_job_posting(current_user_id, current_user_role):
    """Create a new job posting"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        
        # Get status (draft or active)
        status = data.get('status', 'draft')
        
        # Validate required fields only for active jobs (not drafts)
        if status == 'active':
            required_fields = ['title', 'description', 'location', 'job_type', 'deadline']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'error': f'{field} is required for active job postings'}), 400
        else:
            # For drafts, only title and job_type are required
            if not data.get('title'):
                return jsonify({'error': 'Job title is required'}), 400
            if not data.get('job_type'):
                return jsonify({'error': 'Job type is required'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Insert job posting
        query = """
            INSERT INTO job_postings (
                company_id, title, description, location, job_type, 
                ctc_stipend, eligible_departments, minimum_cgpa, passing_year,
                required_skills, backlogs_allowed, selection_rounds, deadline, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        import json
        
        # Handle numeric fields - convert empty strings to None for NULL in database
        ctc_stipend = data.get('ctc_stipend')
        if ctc_stipend == '' or ctc_stipend is None:
            ctc_stipend = None
        
        minimum_cgpa = data.get('minimum_cgpa')
        if minimum_cgpa == '' or minimum_cgpa is None:
            minimum_cgpa = None
        
        passing_year = data.get('passing_year')
        if passing_year == '' or passing_year is None:
            passing_year = None
        
        deadline = data.get('deadline')
        if deadline == '' or deadline is None:
            deadline = None
        
        # Handle text fields - convert empty strings to None for NULL in database
        description = data.get('description')
        if description == '':
            description = None
            
        location = data.get('location')
        if location == '':
            location = None
        
        cursor.execute(query, (
            current_user_id,
            data.get('title', ''),
            description,
            location,
            data.get('job_type', 'internship'),
            ctc_stipend,
            json.dumps(data.get('eligible_departments', [])),
            minimum_cgpa,
            passing_year,
            json.dumps(data.get('required_skills', [])),
            data.get('backlogs_allowed', False),
            json.dumps(data.get('selection_rounds', [])),
            deadline,
            status
        ))
        
        job_id = cursor.lastrowid
        connection.commit()
        cursor.close()
        connection.close()
        
        # Create notification for job posting
        create_notification(
            user_id=current_user_id,
            notification_type='job_posted',
            title='New Job Posted',
            message=f'Your job posting "{data["title"]}" has been created successfully.',
            related_id=job_id,
            related_type='job'
        )
        
        return jsonify({
            'message': 'Job posting created successfully',
            'job_id': job_id
        }), 201
        
    except Exception as e:
        app.logger.error(f"Error creating job posting: {e}")
        return jsonify({'error': 'Failed to create job posting'}), 500

@app.route('/api/company/job/<int:job_id>', methods=['DELETE'])
@token_required
def delete_job(current_user_id, current_user_role, job_id):
    """Delete a job posting (only drafts can be deleted)"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company and is a draft
        cursor.execute("SELECT status FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        job = cursor.fetchone()
        
        if not job:
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        if job['status'] != 'draft':
            return jsonify({'error': 'Only draft jobs can be deleted'}), 400
        
        # Delete job
        cursor.execute("DELETE FROM job_postings WHERE id = %s", (job_id,))
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'message': 'Draft deleted successfully'}), 200
        
    except Exception as e:
        app.logger.error(f"Error deleting job: {e}")
        return jsonify({'error': 'Failed to delete job'}), 500

@app.route('/api/company/job/<int:job_id>/status', methods=['PATCH'])
@token_required
def update_job_status(current_user_id, current_user_role, job_id):
    """Update job posting status"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        status = data.get('status')
        
        if status not in ['draft', 'active', 'closed']:
            return jsonify({'error': 'Invalid status'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company
        cursor.execute("SELECT id FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        if not cursor.fetchone():
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Get job title for notification
        cursor.execute("SELECT title FROM job_postings WHERE id = %s", (job_id,))
        job = cursor.fetchone()
        job_title = job['title'] if job else 'Job'
        
        # Update status
        cursor.execute("UPDATE job_postings SET status = %s WHERE id = %s", (status, job_id))
        connection.commit()
        cursor.close()
        connection.close()
        
        # Create notification for status update
        status_messages = {
            'active': f'Your job posting "{job_title}" is now active and visible to students.',
            'closed': f'Your job posting "{job_title}" has been closed.',
            'draft': f'Your job posting "{job_title}" has been saved as draft.'
        }
        
        create_notification(
            user_id=current_user_id,
            notification_type='job_updated',
            title='Job Status Updated',
            message=status_messages.get(status, f'Job status updated to {status}.'),
            related_id=job_id,
            related_type='job'
        )
        
        return jsonify({'message': 'Job status updated successfully'}), 200
        
    except Exception as e:
        app.logger.error(f"Error updating job status: {e}")
        return jsonify({'error': 'Failed to update job status'}), 500

@app.route('/api/company/job/<int:job_id>', methods=['GET'])
@token_required
def get_job_details(current_user_id, current_user_role, job_id):
    """Get job details for editing"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get job details with company name - verify it belongs to the company
        cursor.execute("""
            SELECT jp.*, cd.company_name 
            FROM job_postings jp
            JOIN company_details cd ON jp.company_id = cd.user_id
            WHERE jp.id = %s AND jp.company_id = %s
        """, (job_id, current_user_id))
        
        job = cursor.fetchone()
        
        if not job:
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Format the response
        import json
        formatted_job = {
            'id': job['id'],
            'company_name': job.get('company_name', ''),
            'title': job['title'],
            'description': job['description'],
            'location': job['location'],
            'job_type': job['job_type'],
            'ctc_stipend': float(job['ctc_stipend']) if job['ctc_stipend'] else None,
            'eligible_departments': json.loads(job['eligible_departments']) if job['eligible_departments'] else [],
            'minimum_cgpa': float(job['minimum_cgpa']) if job['minimum_cgpa'] else None,
            'passing_year': int(job['passing_year']) if job['passing_year'] else None,
            'required_skills': json.loads(job['required_skills']) if job['required_skills'] else [],
            'backlogs_allowed': bool(job['backlogs_allowed']),
            'selection_rounds': json.loads(job['selection_rounds']) if job['selection_rounds'] else [],
            'deadline': job['deadline'].isoformat() if job['deadline'] else None,
            'status': job['status'],
            'created_at': job['created_at'].isoformat() if job['created_at'] else None
        }
        
        cursor.close()
        connection.close()
        
        return jsonify({'job': formatted_job}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching job details: {e}")
        return jsonify({'error': 'Failed to fetch job details'}), 500

@app.route('/api/company/job/<int:job_id>', methods=['PUT'])
@token_required
def update_job_posting(current_user_id, current_user_role, job_id):
    """Update an existing job posting"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        
        # Get status (draft or active)
        status = data.get('status', 'draft')
        
        # Validate required fields only for active jobs (not drafts)
        if status == 'active':
            required_fields = ['title', 'description', 'location', 'job_type', 'deadline']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'error': f'{field} is required for active job postings'}), 400
        else:
            # For drafts, only title and job_type are required
            if not data.get('title'):
                return jsonify({'error': 'Job title is required'}), 400
            if not data.get('job_type'):
                return jsonify({'error': 'Job type is required'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company
        cursor.execute("SELECT id FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        if not cursor.fetchone():
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Handle numeric fields - convert empty strings to None for NULL in database
        ctc_stipend = data.get('ctc_stipend')
        if ctc_stipend == '' or ctc_stipend is None:
            ctc_stipend = None
        
        minimum_cgpa = data.get('minimum_cgpa')
        if minimum_cgpa == '' or minimum_cgpa is None:
            minimum_cgpa = None
        
        passing_year = data.get('passing_year')
        if passing_year == '' or passing_year is None:
            passing_year = None
        
        deadline = data.get('deadline')
        if deadline == '' or deadline is None:
            deadline = None
        
        # Handle text fields - convert empty strings to None for NULL in database
        description = data.get('description')
        if description == '':
            description = None
            
        location = data.get('location')
        if location == '':
            location = None
        
        # Update job posting
        import json
        update_query = """
            UPDATE job_postings SET
                title = %s, description = %s, location = %s, job_type = %s,
                ctc_stipend = %s, eligible_departments = %s, minimum_cgpa = %s,
                passing_year = %s, required_skills = %s, backlogs_allowed = %s,
                selection_rounds = %s, deadline = %s, status = %s, updated_at = %s
            WHERE id = %s AND company_id = %s
        """
        
        cursor.execute(update_query, (
            data.get('title', ''),
            description,
            location,
            data.get('job_type', 'internship'),
            ctc_stipend,
            json.dumps(data.get('eligible_departments', [])),
            minimum_cgpa,
            passing_year,
            json.dumps(data.get('required_skills', [])),
            data.get('backlogs_allowed', False),
            json.dumps(data.get('selection_rounds', [])),
            deadline,
            status,
            datetime.utcnow(),
            job_id,
            current_user_id
        ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        # Create notification for job update
        create_notification(
            user_id=current_user_id,
            notification_type='job_updated',
            title='Job Updated',
            message=f'Your job posting "{data.get("title", "Job")}" has been updated successfully.',
            related_id=job_id,
            related_type='job'
        )
        
        return jsonify({'message': 'Job posting updated successfully', 'job_id': job_id}), 200
        
    except Exception as e:
        app.logger.error(f"Error updating job posting: {e}")
        return jsonify({'error': 'Failed to update job posting'}), 500

@app.route('/api/company/job/<int:job_id>/applications', methods=['GET'])
@token_required
def get_job_applications(current_user_id, current_user_role, job_id):
    """Get applications for a specific job"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company
        cursor.execute("SELECT id FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        if not cursor.fetchone():
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Get applications with student details
        query = """
            SELECT ja.*, u.email, sd.full_name, sd.prn, sd.department, 
                   sd.cgpa, sd.skills, sd.resume_url
            FROM job_applications ja
            JOIN users u ON ja.student_id = u.id
            JOIN student_details sd ON u.id = sd.user_id
            WHERE ja.job_id = %s
            ORDER BY ja.applied_at DESC
        """
        
        cursor.execute(query, (job_id,))
        applications = cursor.fetchall()
        
        # Format response
        formatted_applications = []
        for app in applications:
            skills = []
            if app['skills']:
                try:
                    import json
                    skills = json.loads(app['skills'])
                except:
                    skills = []
            
            formatted_applications.append({
                'id': app['id'],
                'student_name': app['full_name'],
                'prn': app['prn'],
                'department': app['department'],
                'cgpa': float(app['cgpa']) if app['cgpa'] else 0,
                'skills': skills,
                'resume_url': app['resume_url'],
                'status': app['status'],
                'applied_at': app['applied_at'].isoformat() if app['applied_at'] else None
            })
        
        cursor.close()
        connection.close()
        
        return jsonify({'applications': formatted_applications}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching job applications: {e}")
        return jsonify({'error': 'Failed to fetch applications'}), 500

@app.route('/api/company/job/<int:job_id>/applicants', methods=['GET'])
@token_required
def get_job_applicants(current_user_id, current_user_role, job_id):
    """Get applicants for a specific job (alternative endpoint for frontend)"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company and get job title
        cursor.execute("SELECT title FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        job = cursor.fetchone()
        if not job:
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Get applicants with student details
        query = """
            SELECT ja.id, ja.student_id, ja.status, ja.applied_at,
                   u.email, sd.full_name, sd.prn, sd.department, 
                   sd.cgpa, sd.skills, sd.resume_url
            FROM job_applications ja
            JOIN users u ON ja.student_id = u.id
            JOIN student_details sd ON u.id = sd.user_id
            WHERE ja.job_id = %s
            ORDER BY ja.applied_at DESC
        """
        
        cursor.execute(query, (job_id,))
        applicants = cursor.fetchall()
        
        # Format response
        formatted_applicants = []
        for applicant in applicants:
            skills = []
            if applicant['skills']:
                try:
                    import json
                    skills = json.loads(applicant['skills'])
                except:
                    skills = []
            
            formatted_applicants.append({
                'id': applicant['id'],
                'student_id': applicant['student_id'],
                'full_name': applicant['full_name'],
                'prn': applicant['prn'],
                'email': applicant['email'],
                'department': applicant['department'],
                'cgpa': float(applicant['cgpa']) if applicant['cgpa'] else 0,
                'skills': skills,
                'resume_url': applicant['resume_url'],
                'status': applicant['status'],
                'applied_at': applicant['applied_at'].isoformat() if applicant['applied_at'] else None
            })
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'applicants': formatted_applicants,
            'job_title': job['title']
        }), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching job applicants: {e}")
        return jsonify({'error': 'Failed to fetch applicants'}), 500

@app.route('/api/company/job/<int:job_id>/applicant/<int:applicant_id>/status', methods=['PATCH'])
@token_required
def update_applicant_status(current_user_id, current_user_role, job_id, applicant_id):
    """Update applicant status (shortlist/reject)"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        if not data or 'status' not in data:
            return jsonify({'error': 'Status is required'}), 400
        
        status = data['status']
        if status not in ['shortlisted', 'rejected']:
            return jsonify({'error': 'Invalid status. Must be shortlisted or rejected'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company
        cursor.execute("SELECT id FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        if not cursor.fetchone():
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Get applicant and job details for notification
        cursor.execute("""
            SELECT ja.student_id, sd.full_name, jp.title as job_title
            FROM job_applications ja
            JOIN student_details sd ON ja.student_id = sd.user_id
            JOIN job_postings jp ON ja.job_id = jp.id
            WHERE ja.id = %s AND ja.job_id = %s
        """, (applicant_id, job_id))
        
        applicant_info = cursor.fetchone()
        
        # Update applicant status
        cursor.execute("""
            UPDATE job_applications 
            SET status = %s, updated_at = %s
            WHERE id = %s AND job_id = %s
        """, (status, datetime.utcnow(), applicant_id, job_id))
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'Applicant not found'}), 404
        
        connection.commit()
        cursor.close()
        connection.close()
        
        # Create notification for company
        if applicant_info:
            status_action = 'shortlisted' if status == 'shortlisted' else 'rejected'
            create_notification(
                user_id=current_user_id,
                notification_type=f'applicant_{status}',
                title=f'Applicant {status_action.capitalize()}',
                message=f'You have {status_action} {applicant_info["full_name"]} for "{applicant_info["job_title"]}".',
                related_id=job_id,
                related_type='job'
            )
        
        return jsonify({'message': f'Applicant {status} successfully'}), 200
        
    except Exception as e:
        app.logger.error(f"Error updating applicant status: {e}")
        return jsonify({'error': 'Failed to update applicant status'}), 500

@app.route('/api/company/profile', methods=['PUT'])
@token_required
def update_company_profile(current_user_id, current_user_role):
    """Update company profile"""
    try:
        if current_user_role != 'company':
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Profile data is required'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Update company details
        update_fields = []
        update_values = []
        
        # Map frontend fields to database fields
        field_mapping = {
            'company_name': 'company_name',
            'industry': 'industry',
            'description': 'company_description',
            'contact_person_name': 'contact_person_name',
            'contact_email': 'contact_person_email',
            'phone': 'contact_person_phone',
            'website': 'website',
            'address': 'headquarters_location',
            'city': 'city',
            'state': 'state',
            'pincode': 'pincode',
            'established_year': 'established_year',
            'employee_count': 'company_size'
        }
        
        for frontend_field, db_field in field_mapping.items():
            if frontend_field in data:
                update_fields.append(f"{db_field} = %s")
                update_values.append(data[frontend_field])
        
        if update_fields:
            update_values.append(current_user_id)
            query = f"""
                UPDATE company_details 
                SET {', '.join(update_fields)}, updated_at = %s
                WHERE user_id = %s
            """
            update_values.insert(-1, datetime.utcnow())
            cursor.execute(query, update_values)
            connection.commit()
        
        # Get updated profile
        cursor.execute("""
            SELECT company_name, industry, company_description as description,
                   contact_person_name, contact_person_email as contact_email,
                   contact_person_phone as phone, website, headquarters_location as address,
                   city, state, pincode, established_year, company_size as employee_count,
                   logo_url
            FROM company_details
            WHERE user_id = %s
        """, (current_user_id,))
        
        profile = cursor.fetchone()
        cursor.close()
        connection.close()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'profile': profile
        }), 200
        
    except Exception as e:
        app.logger.error(f"Error updating company profile: {e}")
        return jsonify({'error': 'Failed to update profile'}), 500

@app.route('/api/student/profile', methods=['GET'])
@token_required
def get_student_profile(current_user_id, current_user_role):
    """Get student profile (protected route)"""
    try:
        # Ensure user is a student
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        print(f"🔵 [PROFILE] Fetching profile for student ID: {current_user_id}")
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Optimized query with index hints for better performance
        query = """
            SELECT u.id, u.email, u.is_active, u.email_verified, u.created_at,
                   s.full_name, s.prn, s.phone, s.department, s.year, s.semester,
                   s.date_of_birth, s.address, s.cgpa, s.skills, s.resume_url,
                   s.profile_picture_url, s.is_placement_eligible, s.passing_year
            FROM users u
            JOIN student_details s ON u.id = s.user_id
            WHERE u.id = %s AND u.role = 'student'
            LIMIT 1
        """
        
        print(f"🔵 [PROFILE] Executing optimized query for user {current_user_id}")
        start_time = time.time()
        cursor.execute(query, (current_user_id,))
        profile = cursor.fetchone()
        query_time = time.time() - start_time
        print(f"⏱️ [PROFILE] Query executed in {query_time:.3f} seconds")
        
        if not profile:
            print(f"❌ [PROFILE] No profile found for user {current_user_id}")
            # Check if user exists but student_details is missing
            cursor.execute("SELECT id, email FROM users WHERE id = %s AND role = 'student'", (current_user_id,))
            user = cursor.fetchone()
            
            if user:
                print(f"⚠️ [PROFILE] User exists but student_details missing. Creating basic record...")
                # Create basic student_details record
                insert_query = """
                    INSERT INTO student_details (user_id, full_name, prn, created_at, updated_at) 
                    VALUES (%s, %s, %s, NOW(), NOW())
                """
                # Use email as temporary full_name and generate PRN
                temp_prn = f"PRN{current_user_id:06d}"
                cursor.execute(insert_query, (current_user_id, user['email'].split('@')[0], temp_prn))
                connection.commit()
                
                # Fetch the profile again
                cursor.execute(query, (current_user_id,))
                profile = cursor.fetchone()
                print(f"✅ [PROFILE] Created basic student_details record")
            else:
                return jsonify({'error': 'Profile not found'}), 404
        
        # Handle NULL values and provide defaults
        if profile:
            # Convert None values to appropriate defaults
            profile_data = {
                'id': profile['id'],
                'email': profile['email'],
                'is_active': profile['is_active'],
                'email_verified': profile['email_verified'],
                'created_at': profile['created_at'].isoformat() if profile['created_at'] else None,
                'full_name': profile['full_name'] or '',
                'prn': profile['prn'] or '',
                'phone': profile['phone'] or '',
                'department': profile['department'] or '',
                'year': profile['year'] or '',
                'semester': profile['semester'] or '',
                'date_of_birth': profile['date_of_birth'].isoformat() if profile['date_of_birth'] else None,
                'address': profile['address'] or '',
                'cgpa': float(profile['cgpa']) if profile['cgpa'] else None,
                'skills': profile['skills'].split(',') if profile['skills'] else [],
                'resume_url': profile['resume_url'] or '',
                'profile_picture_url': profile['profile_picture_url'] or '',
                'is_placement_eligible': profile['is_placement_eligible'] if profile['is_placement_eligible'] is not None else True,
                'passing_year': profile.get('passing_year') or 2025  # Use DB value or default
            }
            
            # Calculate profile completeness with more comprehensive criteria
            required_fields = ['full_name', 'phone', 'department', 'year', 'semester', 'cgpa', 'passing_year']
            optional_fields = ['date_of_birth', 'address', 'skills', 'resume_url']
            
            # Count required fields (must have all)
            required_completed = sum(1 for field in required_fields if profile_data.get(field))
            required_weight = 70  # 70% weight for required fields
            
            # Count optional fields (nice to have)
            optional_completed = sum(1 for field in optional_fields if profile_data.get(field))
            optional_weight = 30  # 30% weight for optional fields
            
            # Calculate weighted completeness
            required_score = (required_completed / len(required_fields)) * required_weight
            optional_score = (optional_completed / len(optional_fields)) * optional_weight
            profile_data['profile_completeness'] = int(required_score + optional_score)
            
            print(f"✅ [PROFILE] Profile retrieved successfully for {profile_data['full_name']}")
            print(f"📊 [PROFILE] Profile completeness: {profile_data['profile_completeness']}% (Required: {required_completed}/{len(required_fields)}, Optional: {optional_completed}/{len(optional_fields)})")
            
            return jsonify({
                'profile': profile_data
            }), 200
        else:
            return jsonify({'error': 'Profile not found'}), 404
        
    except Error as e:
        print(f"❌ [PROFILE] Database error: {e}")
        app.logger.error(f"Database error getting student profile: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        print(f"❌ [PROFILE] Unexpected error: {e}")
        app.logger.error(f"Unexpected error getting student profile: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()

@app.route('/api/student/profile', methods=['PUT'])
@token_required
def update_student_profile(current_user_id, current_user_role):
    """Update student profile (protected route)"""
    try:
        # Ensure user is a student
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        data = request.get_json()
        
        # Validate and extract data
        allowed_fields = [
            'full_name', 'phone', 'department', 'year', 'semester',
            'date_of_birth', 'address', 'cgpa', 'skills', 'passing_year'
        ]
        
        update_fields = {}
        for field in allowed_fields:
            if field in data:
                update_fields[field] = data[field]
        
        # Handle skills conversion (array to comma-separated string)
        if 'skills' in update_fields:
            if isinstance(update_fields['skills'], list):
                # Handle nested array case (like ['["Python"', '"Vue.JS"', ...])
                skills_list = update_fields['skills']
                if len(skills_list) == 1 and isinstance(skills_list[0], str) and skills_list[0].startswith('['):
                    # This is a stringified array, parse it
                    import json
                    try:
                        skills_list = json.loads(skills_list[0])
                    except:
                        # If parsing fails, split by comma and clean up
                        skills_list = [skill.strip('"') for skill in skills_list[0].strip('[]').split(',')]
                
                # Clean up skills and join
                clean_skills = []
                for skill in skills_list:
                    if isinstance(skill, str):
                        clean_skill = skill.strip().strip('"').strip("'")
                        if clean_skill:
                            clean_skills.append(clean_skill)
                
                update_fields['skills'] = ','.join(clean_skills)
                print(f"🔧 [PROFILE-UPDATE] Converted skills: {update_fields['skills']}")
        
        # Handle year conversion (remove "th Year" suffix)
        if 'year' in update_fields:
            year_value = str(update_fields['year'])
            if 'Year' in year_value:
                # Extract just the number (e.g., "4th Year" -> "4")
                year_number = year_value.split()[0].replace('st', '').replace('nd', '').replace('rd', '').replace('th', '')
                update_fields['year'] = year_number
                print(f"🔧 [PROFILE-UPDATE] Converted year: {year_value} -> {year_number}")
        
        # Handle semester conversion (remove "th Semester" suffix)
        if 'semester' in update_fields:
            semester_value = str(update_fields['semester'])
            if 'Semester' in semester_value:
                # Extract just the number (e.g., "8th Semester" -> "8")
                semester_number = semester_value.split()[0].replace('st', '').replace('nd', '').replace('rd', '').replace('th', '')
                update_fields['semester'] = semester_number
                print(f"🔧 [PROFILE-UPDATE] Converted semester: {semester_value} -> {semester_number}")
        
        # Handle date conversion
        if 'date_of_birth' in update_fields and update_fields['date_of_birth']:
            try:
                # Convert ISO date string to MySQL date format
                date_obj = datetime.fromisoformat(update_fields['date_of_birth'].replace('Z', '+00:00'))
                update_fields['date_of_birth'] = date_obj.date()
            except:
                # If conversion fails, remove the field
                del update_fields['date_of_birth']
        
        if not update_fields:
            return jsonify({'error': 'No valid fields to update'}), 400
        
        print(f"🔵 [PROFILE-UPDATE] Updating fields for user {current_user_id}: {list(update_fields.keys())}")
        
        # Build dynamic update query
        set_clause = ', '.join([f"{field} = %s" for field in update_fields.keys()])
        values = list(update_fields.values())
        values.append(datetime.utcnow())  # updated_at
        values.append(current_user_id)    # WHERE condition
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = f"""
            UPDATE student_details 
            SET {set_clause}, updated_at = %s
            WHERE user_id = %s
        """
        
        print(f"🔵 [PROFILE-UPDATE] Executing query: {query}")
        cursor.execute(query, values)
        connection.commit()
        
        if cursor.rowcount == 0:
            print(f"❌ [PROFILE-UPDATE] No rows updated for user {current_user_id}")
            return jsonify({'error': 'Profile not found or no changes made'}), 404
        
        print(f"✅ [PROFILE-UPDATE] Successfully updated {cursor.rowcount} row(s)")
        
        # Fetch updated profile with proper formatting
        cursor.execute("""
            SELECT u.id, u.email, u.is_active, u.email_verified, u.created_at,
                   s.full_name, s.prn, s.phone, s.department, s.year, s.semester,
                   s.date_of_birth, s.address, s.cgpa, s.skills, s.resume_url,
                   s.profile_picture_url, s.is_placement_eligible, s.passing_year
            FROM users u
            JOIN student_details s ON u.id = s.user_id
            WHERE u.id = %s AND u.role = 'student'
        """, (current_user_id,))
        
        updated_profile = cursor.fetchone()
        
        if updated_profile:
            # Format the response data properly
            profile_data = {
                'id': updated_profile['id'],
                'email': updated_profile['email'],
                'is_active': updated_profile['is_active'],
                'email_verified': updated_profile['email_verified'],
                'created_at': updated_profile['created_at'].isoformat() if updated_profile['created_at'] else None,
                'full_name': updated_profile['full_name'] or '',
                'prn': updated_profile['prn'] or '',
                'phone': updated_profile['phone'] or '',
                'department': updated_profile['department'] or '',
                'year': updated_profile['year'] or '',
                'semester': updated_profile['semester'] or '',
                'date_of_birth': updated_profile['date_of_birth'].isoformat() if updated_profile['date_of_birth'] else None,
                'address': updated_profile['address'] or '',
                'cgpa': float(updated_profile['cgpa']) if updated_profile['cgpa'] else None,
                'skills': updated_profile['skills'].split(',') if updated_profile['skills'] else [],
                'resume_url': updated_profile['resume_url'] or '',
                'profile_picture_url': updated_profile['profile_picture_url'] or '',
                'is_placement_eligible': updated_profile['is_placement_eligible'] if updated_profile['is_placement_eligible'] is not None else True,
                'passing_year': updated_profile.get('passing_year') or 2025  # Use DB value or default
            }
            
            # Calculate profile completeness with more comprehensive criteria
            required_fields = ['full_name', 'phone', 'department', 'year', 'semester', 'cgpa', 'passing_year']
            optional_fields = ['date_of_birth', 'address', 'skills', 'resume_url']
            
            # Count required fields (must have all)
            required_completed = sum(1 for field in required_fields if profile_data.get(field))
            required_weight = 70  # 70% weight for required fields
            
            # Count optional fields (nice to have)
            optional_completed = sum(1 for field in optional_fields if profile_data.get(field))
            optional_weight = 30  # 30% weight for optional fields
            
            # Calculate weighted completeness
            required_score = (required_completed / len(required_fields)) * required_weight
            optional_score = (optional_completed / len(optional_fields)) * optional_weight
            profile_data['profile_completeness'] = int(required_score + optional_score)
            
            print(f"✅ [PROFILE-UPDATE] Profile updated successfully for {profile_data['full_name']}")
            print(f"📊 [PROFILE-UPDATE] Profile completeness: {profile_data['profile_completeness']}% (Required: {required_completed}/{len(required_fields)}, Optional: {optional_completed}/{len(optional_fields)})")
            
            return jsonify({
                'message': 'Profile updated successfully',
                'profile': profile_data
            }), 200
        else:
            return jsonify({'error': 'Failed to fetch updated profile'}), 500
        
    except Error as e:
        app.logger.error(f"Database error updating student profile: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error updating student profile: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()

@app.route('/api/student/forgot-password', methods=['POST'])
def student_forgot_password():
    """Student forgot password endpoint"""
    try:
        data = request.get_json()
        
        if not data.get('email'):
            return jsonify({'error': 'Email is required'}), 400
        
        email = data['email'].strip().lower()
        
        if not validate_email(email):
            return jsonify({'error': 'Invalid email format'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if user exists
        cursor.execute("""
            SELECT u.id FROM users u 
            WHERE u.email = %s AND u.role = 'student' AND u.is_active = TRUE
        """, (email,))
        
        user = cursor.fetchone()
        
        if not user:
            # Don't reveal if email exists or not for security
            return jsonify({
                'message': 'If the email exists, a password reset link has been sent.'
            }), 200
        
        # Generate reset token (in production, send email with this token)
        import secrets
        reset_token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=1)  # 1 hour expiry
        
        # Store reset token
        cursor.execute("""
            INSERT INTO password_reset_tokens (user_id, token, expires_at, created_at)
            VALUES (%s, %s, %s, %s)
        """, (user['id'], reset_token, expires_at, datetime.utcnow()))
        
        connection.commit()
        
        # In production, send email here
        app.logger.info(f"Password reset token generated for user {user['id']}: {reset_token}")
        
        return jsonify({
            'message': 'If the email exists, a password reset link has been sent.',
            'reset_token': reset_token  # Remove this in production
        }), 200
        
    except Error as e:
        app.logger.error(f"Database error during forgot password: {e}")
        return jsonify({'error': 'Database connection failed'}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error during forgot password: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()

# =====================================================
# NOTIFICATION ENDPOINTS
# =====================================================

def create_notification(user_id, notification_type, title, message, related_id=None, related_type=None):
    """Helper function to create a notification"""
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor()
        
        cursor.execute("""
            INSERT INTO notifications (user_id, type, title, message, related_id, related_type)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, notification_type, title, message, related_id, related_type))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [NOTIFICATION] Created notification for user {user_id}: {title}")
        return True
    except Exception as e:
        print(f"❌ [NOTIFICATION] Error creating notification: {e}")
        return False

@app.route('/api/notifications', methods=['GET'])
@token_required
def get_notifications(current_user_id, current_user_role):
    """Get all notifications for current user"""
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if notifications table exists
        cursor.execute("SHOW TABLES LIKE 'notifications'")
        if not cursor.fetchone():
            cursor.close()
            connection.close()
            return jsonify({'notifications': [], 'unread_count': 0}), 200
        
        # Get notifications
        cursor.execute("""
            SELECT * FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 50
        """, (current_user_id,))
        
        notifications = cursor.fetchall()
        
        # Get unread count
        cursor.execute("""
            SELECT COUNT(*) as count FROM notifications
            WHERE user_id = %s AND is_read = FALSE
        """, (current_user_id,))
        
        unread_count = cursor.fetchone()['count']
        
        # Format notifications
        formatted_notifications = []
        for notif in notifications:
            formatted_notifications.append({
                'id': notif['id'],
                'type': notif['type'],
                'title': notif['title'],
                'message': notif['message'],
                'related_id': notif['related_id'],
                'related_type': notif['related_type'],
                'is_read': bool(notif['is_read']),
                'created_at': notif['created_at'].isoformat() if notif['created_at'] else None
            })
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'notifications': formatted_notifications,
            'unread_count': unread_count
        }), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching notifications: {e}")
        return jsonify({'notifications': [], 'unread_count': 0}), 200

@app.route('/api/notifications/<int:notification_id>/read', methods=['PATCH'])
@token_required
def mark_notification_read(current_user_id, current_user_role, notification_id):
    """Mark a notification as read"""
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE notifications
            SET is_read = TRUE
            WHERE id = %s AND user_id = %s
        """, (notification_id, current_user_id))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'message': 'Notification marked as read'}), 200
        
    except Exception as e:
        app.logger.error(f"Error marking notification as read: {e}")
        return jsonify({'error': 'Failed to mark notification as read'}), 500

@app.route('/api/notifications/read-all', methods=['PATCH'])
@token_required
def mark_all_notifications_read(current_user_id, current_user_role):
    """Mark all notifications as read"""
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor()
        
        cursor.execute("""
            UPDATE notifications
            SET is_read = TRUE
            WHERE user_id = %s AND is_read = FALSE
        """, (current_user_id,))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'message': 'All notifications marked as read'}), 200
        
    except Exception as e:
        app.logger.error(f"Error marking all notifications as read: {e}")
        return jsonify({'error': 'Failed to mark notifications as read'}), 500

@app.route('/api/notifications/<int:notification_id>', methods=['DELETE'])
@token_required
def delete_notification(current_user_id, current_user_role, notification_id):
    """Delete a notification"""
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor()
        
        cursor.execute("""
            DELETE FROM notifications
            WHERE id = %s AND user_id = %s
        """, (notification_id, current_user_id))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'message': 'Notification deleted'}), 200
        
    except Exception as e:
        app.logger.error(f"Error deleting notification: {e}")
        return jsonify({'error': 'Failed to delete notification'}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({'error': 'Internal server error'}), 500

# =====================================================
# STUDENT DASHBOARD API ENDPOINTS
# =====================================================

@app.route('/api/student/dashboard/stats', methods=['GET'])
@token_required
def get_student_dashboard_stats(current_user_id, current_user_role):
    """Get student dashboard statistics"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get total opportunities count
        cursor.execute("SELECT COUNT(*) as count FROM job_postings WHERE status = 'active'")
        total_opportunities = cursor.fetchone()['count'] or 0
        
        # Get eligible opportunities count (simplified - would need student profile matching)
        cursor.execute("SELECT COUNT(*) as count FROM job_postings WHERE status = 'active'")
        eligible_opportunities = cursor.fetchone()['count'] or 0
        
        # Get applications sent count
        cursor.execute("""
            SELECT COUNT(*) as count FROM job_applications 
            WHERE student_id = %s
        """, (current_user_id,))
        applications_sent = cursor.fetchone()['count'] or 0
        
        # Get interviews taken count
        cursor.execute("""
            SELECT COUNT(*) as count FROM mock_interviews 
            WHERE student_id = %s
        """, (current_user_id,))
        interviews_taken = cursor.fetchone()['count'] or 0
        
        # Get roadmaps generated count
        cursor.execute("""
            SELECT COUNT(*) as count FROM ai_roadmaps 
            WHERE student_id = %s
        """, (current_user_id,))
        roadmaps_generated = cursor.fetchone()['count'] or 0
        
        # Calculate profile completeness (simplified)
        profile_completeness = 75  # Placeholder
        
        cursor.close()
        connection.close()
        
        return jsonify({
            'stats': {
                'total_opportunities': total_opportunities,
                'eligible_opportunities': eligible_opportunities,
                'applications_sent': applications_sent,
                'interviews_taken': interviews_taken,
                'roadmaps_generated': roadmaps_generated,
                'profile_completeness': profile_completeness
            }
        }), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching student dashboard stats: {e}")
        return jsonify({
            'stats': {
                'total_opportunities': 0,
                'eligible_opportunities': 0,
                'applications_sent': 0,
                'interviews_taken': 0,
                'roadmaps_generated': 0,
                'profile_completeness': 0
            }
        }), 200

@app.route('/api/student/opportunities', methods=['GET'])
@token_required
def get_student_opportunities(current_user_id, current_user_role):
    """Get placement opportunities for student"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get all active job postings with company details
        query = """
            SELECT jp.*, cd.company_name,
                   CASE 
                       WHEN ja.id IS NOT NULL THEN 'applied'
                       ELSE 'eligible'
                   END as eligibility_status,
                   ja.status as application_status
            FROM job_postings jp
            JOIN company_details cd ON jp.company_id = cd.user_id
            LEFT JOIN job_applications ja ON jp.id = ja.job_id AND ja.student_id = %s
            WHERE jp.status = 'active'
            ORDER BY jp.deadline ASC
        """
        
        cursor.execute(query, (current_user_id,))
        opportunities = cursor.fetchall()
        
        # Format the response
        formatted_opportunities = []
        for opp in opportunities:
            import json
            formatted_opp = {
                'id': opp['id'],
                'company_name': opp['company_name'],
                'title': opp['title'],
                'job_type': opp['job_type'],
                'location': opp['location'],
                'ctc_stipend': float(opp['ctc_stipend']) if opp['ctc_stipend'] else 0,
                'eligible_departments': json.loads(opp['eligible_departments']) if opp['eligible_departments'] else [],
                'minimum_cgpa': float(opp['minimum_cgpa']) if opp['minimum_cgpa'] else 0,
                'passing_year': int(opp['passing_year']) if opp['passing_year'] else 0,
                'required_skills': json.loads(opp['required_skills']) if opp['required_skills'] else [],
                'deadline': opp['deadline'].isoformat() if opp['deadline'] else None,
                'status': opp['status'],
                'eligibility_status': opp['eligibility_status'],
                'application_status': opp['application_status']
            }
            formatted_opportunities.append(formatted_opp)
        
        cursor.close()
        connection.close()
        
        return jsonify({'opportunities': formatted_opportunities}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching opportunities: {e}")
        return jsonify({'opportunities': []}), 200

@app.route('/api/student/opportunity/<int:opportunity_id>', methods=['GET'])
@token_required
def get_opportunity_details(current_user_id, current_user_role, opportunity_id):
    """Get detailed information about a specific opportunity"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get opportunity details with company info
        query = """
            SELECT jp.*, cd.company_name, cd.company_description, cd.website
            FROM job_postings jp
            JOIN company_details cd ON jp.company_id = cd.user_id
            WHERE jp.id = %s AND jp.status = 'active'
        """
        
        cursor.execute(query, (opportunity_id,))
        opportunity = cursor.fetchone()
        
        if not opportunity:
            return jsonify({'error': 'Opportunity not found'}), 404
        
        # Format the response
        import json
        formatted_opportunity = {
            'id': opportunity['id'],
            'company_name': opportunity['company_name'],
            'company_description': opportunity['company_description'],
            'website': opportunity['website'],
            'title': opportunity['title'],
            'description': opportunity['description'],
            'job_type': opportunity['job_type'],
            'location': opportunity['location'],
            'ctc_stipend': float(opportunity['ctc_stipend']) if opportunity['ctc_stipend'] else 0,
            'eligible_departments': json.loads(opportunity['eligible_departments']) if opportunity['eligible_departments'] else [],
            'minimum_cgpa': float(opportunity['minimum_cgpa']) if opportunity['minimum_cgpa'] else 0,
            'passing_year': int(opportunity['passing_year']) if opportunity['passing_year'] else 0,
            'required_skills': json.loads(opportunity['required_skills']) if opportunity['required_skills'] else [],
            'backlogs_allowed': bool(opportunity['backlogs_allowed']),
            'selection_rounds': json.loads(opportunity['selection_rounds']) if opportunity['selection_rounds'] else [],
            'deadline': opportunity['deadline'].isoformat() if opportunity['deadline'] else None,
            'status': opportunity['status']
        }
        
        cursor.close()
        connection.close()
        
        return jsonify({'opportunity': formatted_opportunity}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching opportunity details: {e}")
        return jsonify({'error': 'Failed to fetch opportunity details'}), 500

@app.route('/api/student/opportunity/<int:opportunity_id>/apply', methods=['POST'])
@token_required
def apply_to_opportunity(current_user_id, current_user_role, opportunity_id):
    """Apply to a job opportunity"""
    print(f"🔵 [APPLY] Apply request - User: {current_user_id}, Opportunity: {opportunity_id}")
    try:
        if current_user_role != 'student':
            print(f"❌ [APPLY] Access denied - Role: {current_user_role}")
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if opportunity exists and is active
        print(f"🔵 [APPLY] Checking opportunity {opportunity_id}")
        cursor.execute("SELECT id, title, status FROM job_postings WHERE id = %s", (opportunity_id,))
        opportunity = cursor.fetchone()
        
        if not opportunity:
            print(f"❌ [APPLY] Opportunity {opportunity_id} not found")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Opportunity not found'}), 404
        
        if opportunity['status'] != 'active':
            print(f"❌ [APPLY] Opportunity {opportunity_id} not active (status: {opportunity['status']})")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Opportunity not found or not active'}), 404
        
        print(f"✅ [APPLY] Opportunity found: {opportunity['title']}")
        
        # Check if already applied
        print(f"🔵 [APPLY] Checking existing application")
        cursor.execute("SELECT id FROM job_applications WHERE job_id = %s AND student_id = %s", (opportunity_id, current_user_id))
        existing_application = cursor.fetchone()
        
        if existing_application:
            print(f"❌ [APPLY] Already applied - Application ID: {existing_application['id']}")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Already applied to this opportunity'}), 400
        
        print(f"✅ [APPLY] No existing application found")
        
        # Create application
        print(f"🔵 [APPLY] Creating application")
        cursor.execute("""
            INSERT INTO job_applications (job_id, student_id, status, applied_at)
            VALUES (%s, %s, 'applied', %s)
        """, (opportunity_id, current_user_id, datetime.utcnow()))
        
        application_id = cursor.lastrowid
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [APPLY] Application created successfully - ID: {application_id}")
        return jsonify({
            'message': 'Application submitted successfully',
            'application_id': application_id
        }), 201
        
    except Error as e:
        print(f"❌ [APPLY] Database error: {e}")
        app.logger.error(f"Database error applying to opportunity: {e}")
        return jsonify({'error': 'Database error occurred. Please try again.'}), 500
    except Exception as e:
        print(f"❌ [APPLY] Unexpected error: {e}")
        app.logger.error(f"Error applying to opportunity: {e}")
        return jsonify({'error': 'Failed to submit application'}), 500

@app.route('/api/student/resume/upload', methods=['POST'])
@token_required
def upload_resume(current_user_id, current_user_role):
    """Upload and process resume using AI"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        # Check if file was uploaded
        if 'resume' not in request.files:
            return jsonify({'error': 'No resume file provided'}), 400
        
        file = request.files['resume']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file type
        allowed_extensions = {'pdf', 'doc', 'docx'}
        file_extension = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_extension not in allowed_extensions:
            return jsonify({'error': 'Only PDF, DOC, and DOCX files are allowed'}), 400
        
        # Save uploaded file temporarily
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_extension}') as temp_file:
            file.save(temp_file.name)
            temp_file_path = temp_file.name
        
        try:
            # Extract text from file
            from utils.pdf_extractor import extract_text_from_file
            extracted_text = extract_text_from_file(temp_file_path)
            
            if extracted_text.startswith('Error:'):
                return jsonify({'error': f'File processing failed: {extracted_text}'}), 400
            
            # Try to parse resume using OpenRouter AI
            try:
                from utils.deepseek_client import OpenRouterAIClient
                parser = OpenRouterAIClient()
                resume_data = parser.parse_resume_text(extracted_text)
                
                # Add raw text to response
                resume_data['raw_text'] = extracted_text
                resume_data['extracted_at'] = datetime.utcnow().isoformat()
                resume_data['parsing_method'] = 'openrouter_ai'
                
                print("✅ [RESUME] Successfully parsed with OpenRouter AI")
                return jsonify({'resume_data': resume_data}), 200
                
            except Exception as openrouter_error:
                error_message = str(openrouter_error)
                print(f"⚠️ [RESUME] OpenRouter AI parsing failed: {openrouter_error}")
                
                # Check if it's a rate limiting issue
                if "rate-limited" in error_message.lower() or "429" in error_message:
                    parsing_note = 'AI parsing temporarily unavailable due to high demand. Please try again in a few minutes, or review and edit the extracted text manually.'
                    parsing_method = 'text_extraction_rate_limited'
                else:
                    parsing_note = 'AI parsing unavailable. Please review and edit the extracted text manually.'
                    parsing_method = 'text_extraction_only'
                
                # Fallback to basic text extraction
                resume_data = {
                    'name': '',
                    'email': '',
                    'phone': '',
                    'education': [],
                    'skills': [],
                    'projects': [],
                    'experience': [],
                    'certifications': [],
                    'achievements': [],
                    'raw_text': extracted_text,
                    'extracted_at': datetime.utcnow().isoformat(),
                    'parsing_method': parsing_method,
                    'parsing_note': parsing_note
                }
                
                # Try to extract basic information using simple text processing
                lines = extracted_text.split('\n')
                
                # Simple email extraction
                import re
                email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                emails = re.findall(email_pattern, extracted_text)
                if emails:
                    resume_data['email'] = emails[0]
                
                # Simple phone extraction
                phone_pattern = r'[\+]?[1-9]?[0-9]{7,15}'
                phones = re.findall(phone_pattern, extracted_text)
                if phones:
                    resume_data['phone'] = phones[0]
                
                # Try to extract name (first non-empty line that's not too long)
                for line in lines[:10]:  # Check first 10 lines
                    line = line.strip()
                    if line and len(line) < 50 and not any(char.isdigit() for char in line) and '@' not in line:
                        resume_data['name'] = line
                        break
                
                print("✅ [RESUME] Fallback text extraction completed")
                return jsonify({'resume_data': resume_data}), 200
            
        except Exception as e:
            app.logger.error(f"Error processing resume: {e}")
            return jsonify({'error': 'Failed to process resume file'}), 500
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except:
                pass
        
    except Exception as e:
        app.logger.error(f"Error uploading resume: {e}")
        return jsonify({'error': 'Failed to upload resume'}), 500

@app.route('/api/student/resume/get', methods=['GET'])
@token_required
def get_resume_data(current_user_id, current_user_role):
    """Get existing resume data for student"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get existing resume data - only select columns that definitely exist
        cursor.execute("""
            SELECT student_id, name, email, phone, education, skills, projects, 
                   experience, certifications, achievements, raw_text, extracted_at
            FROM student_resumes 
            WHERE student_id = %s
            ORDER BY extracted_at DESC
            LIMIT 1
        """, (current_user_id,))
        
        resume_data = cursor.fetchone()
        cursor.close()
        connection.close()
        
        if resume_data:
            # Parse JSON fields
            import json
            try:
                resume_data['education'] = json.loads(resume_data['education']) if resume_data['education'] else []
                resume_data['skills'] = json.loads(resume_data['skills']) if resume_data['skills'] else []
                resume_data['projects'] = json.loads(resume_data['projects']) if resume_data['projects'] else []
                resume_data['experience'] = json.loads(resume_data['experience']) if resume_data['experience'] else []
                resume_data['certifications'] = json.loads(resume_data['certifications']) if resume_data['certifications'] else []
                resume_data['achievements'] = json.loads(resume_data['achievements']) if resume_data['achievements'] else []
            except json.JSONDecodeError as e:
                print(f"⚠️ [RESUME] Error parsing JSON fields: {e}")
                # Set empty arrays if JSON parsing fails
                resume_data['education'] = []
                resume_data['skills'] = []
                resume_data['projects'] = []
                resume_data['experience'] = []
                resume_data['certifications'] = []
                resume_data['achievements'] = []
            
            # Convert datetime fields to ISO format for frontend
            if resume_data.get('extracted_at'):
                resume_data['extracted_at'] = resume_data['extracted_at'].isoformat() + 'Z'
            
            # Add missing datetime fields for frontend compatibility
            resume_data['created_at'] = resume_data.get('extracted_at')
            resume_data['updated_at'] = resume_data.get('extracted_at')
            
            print(f"✅ [RESUME] Found existing resume data for student {current_user_id}")
            return jsonify({'resume_data': resume_data, 'has_existing_data': True}), 200
        else:
            print(f"🔵 [RESUME] No existing resume data found for student {current_user_id}")
            return jsonify({'resume_data': None, 'has_existing_data': False}), 200
        
    except Error as e:
        print(f"❌ [RESUME] Database error: {e}")
        return jsonify({'error': 'Failed to retrieve resume data'}), 500
    except Exception as e:
        print(f"❌ [RESUME] Unexpected error: {e}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/student/resume/save', methods=['POST'])
@token_required
def save_resume_data(current_user_id, current_user_role):
    """Save processed resume data to student profile"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        data = request.get_json()
        
        # Convert ISO datetime to MySQL format
        extracted_at = data.get('extracted_at')
        if extracted_at:
            try:
                # Parse ISO datetime and convert to MySQL format
                from datetime import datetime
                dt = datetime.fromisoformat(extracted_at.replace('Z', '+00:00'))
                extracted_at_mysql = dt.strftime('%Y-%m-%d %H:%M:%S')
            except (ValueError, AttributeError) as e:
                print(f"⚠️ [RESUME] Error parsing datetime {extracted_at}: {e}")
                extracted_at_mysql = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        else:
            extracted_at_mysql = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if resume already exists for this student
        cursor.execute("SELECT id FROM student_resumes WHERE student_id = %s", (current_user_id,))
        existing_resume = cursor.fetchone()
        
        import json
        
        if existing_resume:
            # Update existing resume
            print(f"🔵 [RESUME] Updating existing resume for student {current_user_id}")
            cursor.execute("""
                UPDATE student_resumes SET
                    name = %s,
                    email = %s,
                    phone = %s,
                    education = %s,
                    skills = %s,
                    projects = %s,
                    experience = %s,
                    certifications = %s,
                    achievements = %s,
                    raw_text = %s,
                    extracted_at = %s,
                    updated_at = NOW()
                WHERE student_id = %s
            """, (
                data.get('name', ''),
                data.get('email', ''),
                data.get('phone', ''),
                json.dumps(data.get('education', [])),
                json.dumps(data.get('skills', [])),
                json.dumps(data.get('projects', [])),
                json.dumps(data.get('experience', [])),
                json.dumps(data.get('certifications', [])),
                json.dumps(data.get('achievements', [])),
                data.get('raw_text', ''),
                extracted_at_mysql,  # Use converted datetime
                current_user_id
            ))
        else:
            # Insert new resume
            print(f"🔵 [RESUME] Creating new resume for student {current_user_id}")
            cursor.execute("""
                INSERT INTO student_resumes (
                    student_id, name, email, phone, education, skills, 
                    projects, experience, certifications, achievements, 
                    raw_text, extracted_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                current_user_id,
                data.get('name', ''),
                data.get('email', ''),
                data.get('phone', ''),
                json.dumps(data.get('education', [])),
                json.dumps(data.get('skills', [])),
                json.dumps(data.get('projects', [])),
                json.dumps(data.get('experience', [])),
                json.dumps(data.get('certifications', [])),
                json.dumps(data.get('achievements', [])),
                data.get('raw_text', ''),
                extracted_at_mysql  # Use converted datetime
            ))
        
        # Also update student_details with key information and resume status
        cursor.execute("""
            UPDATE student_details SET
                full_name = COALESCE(NULLIF(%s, ''), full_name),
                phone = COALESCE(NULLIF(%s, ''), phone),
                skills = %s,
                resume_url = 'uploaded',
                updated_at = NOW()
            WHERE user_id = %s
        """, (
            data.get('name', ''),
            data.get('phone', ''),
            ','.join(data.get('skills', [])) if isinstance(data.get('skills', []), list) else json.dumps(data.get('skills', [])),
            current_user_id
        ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print(f"✅ [RESUME] Resume data saved successfully for student {current_user_id}")
        return jsonify({'message': 'Resume data saved successfully'}), 200
        
    except Error as e:
        print(f"❌ [RESUME] Database error: {e}")
        app.logger.error(f"Database error saving resume data: {e}")
        return jsonify({'error': 'Database error occurred. Please try again.'}), 500
    except Exception as e:
        print(f"❌ [RESUME] Unexpected error: {e}")
        app.logger.error(f"Error saving resume data: {e}")
        return jsonify({'error': 'Failed to save resume data'}), 500

@app.route('/api/student/ai/roadmap', methods=['POST'])
@token_required
def generate_ai_roadmap(current_user_id, current_user_role):
    """Generate AI roadmap using DeepSeek R1"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        data = request.get_json()
        target_skill = data.get('target_skill')
        target_company = data.get('target_company')
        duration = data.get('duration', '3 months')
        difficulty = data.get('difficulty', 'intermediate')
        
        if not target_skill:
            return jsonify({'error': 'Target skill is required'}), 400
        
        try:
            # Generate roadmap using OpenRouter with DeepSeek R1
            from utils.openrouter_client import OpenRouterRoadmapGenerator
            generator = OpenRouterRoadmapGenerator()
            roadmap_data = generator.generate_roadmap(
                target_skill=target_skill,
                target_company=target_company,
                duration=duration,
                difficulty=difficulty
            )
            
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            # Save roadmap to database
            import json
            cursor.execute("""
                INSERT INTO ai_roadmaps (
                    student_id, target_skill, target_company, duration, 
                    difficulty_level, roadmap_data, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                current_user_id,
                target_skill,
                target_company,
                duration,
                difficulty,
                json.dumps(roadmap_data),
                datetime.utcnow()
            ))
            
            roadmap_id = cursor.lastrowid
            connection.commit()
            cursor.close()
            connection.close()
            
            return jsonify({
                'roadmap': {
                    'id': roadmap_id,
                    'target_skill': target_skill,
                    'target_company': target_company,
                    'duration': duration,
                    'difficulty_level': difficulty,
                    'roadmap_data': roadmap_data,
                    'created_at': datetime.utcnow().isoformat()
                }
            }), 201
            
        except ValueError as e:
            if "OPENROUTER_API_KEY" in str(e):
                return jsonify({'error': 'OpenRouter API key not configured. Please contact administrator.'}), 500
            return jsonify({'error': f'AI roadmap generation failed: {str(e)}'}), 500
        except Exception as e:
            app.logger.error(f"Error generating roadmap with AI: {e}")
            # Return fallback roadmap on AI failure
            fallback_roadmap = {
                'skill_breakdown': [
                    {
                        'skill': target_skill,
                        'importance': 'high',
                        'estimated_time': duration,
                        'prerequisites': []
                    }
                ],
                'learning_phases': [
                    {
                        'phase_number': 1,
                        'title': f'Introduction to {target_skill}',
                        'description': f'Learn the fundamentals of {target_skill}',
                        'duration': '2 weeks',
                        'topics': [f'Basic {target_skill} concepts'],
                        'deliverables': ['Complete basic tutorial']
                    }
                ],
                'weekly_plan': [],
                'practice_suggestions': [],
                'resources': [],
                'milestones': [],
                'generation_note': 'This is a fallback roadmap due to AI service unavailability.'
            }
            
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            import json
            cursor.execute("""
                INSERT INTO ai_roadmaps (
                    student_id, target_skill, target_company, duration, 
                    difficulty_level, roadmap_data, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                current_user_id,
                target_skill,
                target_company,
                duration,
                difficulty,
                json.dumps(fallback_roadmap),
                datetime.utcnow()
            ))
            
            roadmap_id = cursor.lastrowid
            connection.commit()
            cursor.close()
            connection.close()
            
            return jsonify({
                'roadmap': {
                    'id': roadmap_id,
                    'target_skill': target_skill,
                    'target_company': target_company,
                    'duration': duration,
                    'difficulty_level': difficulty,
                    'roadmap_data': fallback_roadmap,
                    'created_at': datetime.utcnow().isoformat()
                }
            }), 201
        
    except Exception as e:
        app.logger.error(f"Error generating roadmap: {e}")
        return jsonify({'error': 'Failed to generate roadmap'}), 500

@app.route('/api/student/roadmaps', methods=['GET'])
@token_required
def get_student_roadmaps(current_user_id, current_user_role):
    """Get all roadmaps for student"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT * FROM ai_roadmaps 
            WHERE student_id = %s 
            ORDER BY created_at DESC
        """, (current_user_id,))
        
        roadmaps = cursor.fetchall()
        
        # Format roadmaps
        formatted_roadmaps = []
        for roadmap in roadmaps:
            import json
            formatted_roadmap = {
                'id': roadmap['id'],
                'target_skill': roadmap['target_skill'],
                'target_company': roadmap['target_company'],
                'duration': roadmap['duration'],
                'roadmap_data': json.loads(roadmap['roadmap_data']) if roadmap['roadmap_data'] else {},
                'created_at': roadmap['created_at'].isoformat() if roadmap['created_at'] else None
            }
            formatted_roadmaps.append(formatted_roadmap)
        
        cursor.close()
        connection.close()
        
        return jsonify({'roadmaps': formatted_roadmaps}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching roadmaps: {e}")
        return jsonify({'roadmaps': []}), 200

@app.route('/api/student/mock-interview/start', methods=['POST'])
@token_required
def start_mock_interview(current_user_id, current_user_role):
    """Start a new mock interview session"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        data = request.get_json()
        interview_type = data.get('interview_type', 'hr')
        difficulty = data.get('difficulty', 'medium')
        num_questions = data.get('num_questions', 5)
        
        try:
            # Generate interview questions using OpenRouter AI
            from utils.deepseek_client import OpenRouterAIClient
            generator = OpenRouterAIClient()
            questions = generator.generate_interview_questions(
                interview_type=interview_type,
                difficulty=difficulty,
                num_questions=num_questions
            )
            
            if not questions:
                # Fallback questions if AI fails
                questions = [
                    {
                        'question': 'Tell me about yourself and your background.',
                        'type': interview_type,
                        'expected_duration': 3,
                        'hints': ['Focus on relevant experience', 'Keep it concise']
                    },
                    {
                        'question': 'What are your greatest strengths?',
                        'type': interview_type,
                        'expected_duration': 2,
                        'hints': ['Provide specific examples', 'Relate to the role']
                    }
                ]
            
            connection = db_manager.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            # Create mock interview record
            import json
            cursor.execute("""
                INSERT INTO mock_interviews (
                    student_id, interview_type, difficulty, duration_minutes,
                    questions, status, started_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                current_user_id,
                interview_type,
                difficulty,
                num_questions * 3,  # Estimated duration
                json.dumps(questions),
                'in_progress',
                datetime.utcnow()
            ))
            
            interview_id = cursor.lastrowid
            connection.commit()
            cursor.close()
            connection.close()
            
            # Format response
            interview_data = {
                'id': interview_id,
                'interview_type': interview_type,
                'difficulty': difficulty,
                'duration_minutes': num_questions * 3,
                'questions': questions,
                'responses': [],
                'score': 0,
                'feedback': {},
                'status': 'in_progress',
                'started_at': datetime.utcnow().isoformat()
            }
            
            return jsonify({'interview': interview_data}), 201
            
        except ValueError as e:
            if "GROQ_API_KEY" in str(e):
                return jsonify({'error': 'Groq API key not configured. Please contact administrator.'}), 500
            return jsonify({'error': f'AI question generation failed: {str(e)}'}), 500
        except Exception as e:
            app.logger.error(f"Error generating interview questions: {e}")
            return jsonify({'error': 'Failed to generate interview questions'}), 500
        
    except Exception as e:
        app.logger.error(f"Error starting mock interview: {e}")
        return jsonify({'error': 'Failed to start interview'}), 500

@app.route('/api/student/mock-interviews', methods=['GET'])
@token_required
def get_interview_history(current_user_id, current_user_role):
    """Get mock interview history for student"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT * FROM mock_interviews 
            WHERE student_id = %s 
            ORDER BY started_at DESC
        """, (current_user_id,))
        
        interviews = cursor.fetchall()
        
        # Format interviews
        formatted_interviews = []
        for interview in interviews:
            import json
            formatted_interview = {
                'id': interview['id'],
                'interview_type': interview['interview_type'],
                'difficulty': interview['difficulty'],
                'duration_minutes': interview['duration_minutes'],
                'questions': json.loads(interview['questions']) if interview['questions'] else [],
                'responses': json.loads(interview['responses']) if interview['responses'] else [],
                'score': interview['score'] or 0,
                'feedback': json.loads(interview['feedback']) if interview['feedback'] else {},
                'status': interview['status'],
                'started_at': interview['started_at'].isoformat() if interview['started_at'] else None,
                'completed_at': interview['completed_at'].isoformat() if interview['completed_at'] else None
            }
            formatted_interviews.append(formatted_interview)
        
        cursor.close()
        connection.close()
        
        return jsonify({'interviews': formatted_interviews}), 200
        
    except Exception as e:
        app.logger.error(f"Error fetching interview history: {e}")
        return jsonify({'interviews': []}), 200

@app.route('/api/student/mock-interview/<int:interview_id>/respond', methods=['POST'])
@token_required
def submit_interview_response(current_user_id, current_user_role, interview_id):
    """Submit response to interview question"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        data = request.get_json()
        question_id = data.get('question_id')
        response = data.get('response')
        
        if not response:
            return jsonify({'error': 'Response is required'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get interview details
        cursor.execute("""
            SELECT * FROM mock_interviews 
            WHERE id = %s AND student_id = %s
        """, (interview_id, current_user_id))
        
        interview = cursor.fetchone()
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        if interview['status'] != 'in_progress':
            return jsonify({'error': 'Interview is not in progress'}), 400
        
        # Update responses
        import json
        responses = json.loads(interview['responses']) if interview['responses'] else []
        
        # Add or update response
        response_data = {
            'question_id': question_id,
            'response': response,
            'time_taken': data.get('time_taken', 0),
            'confidence_level': data.get('confidence_level', 5)
        }
        
        # Remove existing response for this question if any
        responses = [r for r in responses if r.get('question_id') != question_id]
        responses.append(response_data)
        
        # Update interview
        cursor.execute("""
            UPDATE mock_interviews 
            SET responses = %s
            WHERE id = %s
        """, (json.dumps(responses), interview_id))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'message': 'Response submitted successfully'}), 200
        
    except Exception as e:
        app.logger.error(f"Error submitting interview response: {e}")
        return jsonify({'error': 'Failed to submit response'}), 500

@app.route('/api/student/mock-interview/<int:interview_id>/complete', methods=['POST'])
@token_required
def complete_interview(current_user_id, current_user_role, interview_id):
    """Complete interview and generate feedback"""
    try:
        if current_user_role != 'student':
            return jsonify({'error': 'Access denied. Student role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get interview details
        cursor.execute("""
            SELECT * FROM mock_interviews 
            WHERE id = %s AND student_id = %s
        """, (interview_id, current_user_id))
        
        interview = cursor.fetchone()
        if not interview:
            return jsonify({'error': 'Interview not found'}), 404
        
        if interview['status'] != 'in_progress':
            return jsonify({'error': 'Interview is not in progress'}), 400
        
        import json
        questions = json.loads(interview['questions']) if interview['questions'] else []
        responses = json.loads(interview['responses']) if interview['responses'] else []
        
        try:
            # Generate feedback using OpenRouter AI
            from utils.deepseek_client import OpenRouterAIClient
            generator = OpenRouterAIClient()
            
            # Evaluate each response
            total_score = 0
            detailed_feedback = []
            
            for response in responses:
                question_text = next((q['question'] for q in questions if q.get('id') == response['question_id']), 'Unknown question')
                
                evaluation = generator.evaluate_interview_response(
                    question=question_text,
                    response=response['response'],
                    interview_type=interview['interview_type']
                )
                
                total_score += evaluation.get('score', 50)
                detailed_feedback.append({
                    'question': question_text,
                    'response': response['response'],
                    'evaluation': evaluation
                })
            
            # Calculate average score
            average_score = total_score / len(responses) if responses else 0
            
            # Generate overall feedback
            feedback = {
                'overall_score': round(average_score, 1),
                'category_scores': {
                    'communication': round(average_score * 0.9, 1),
                    'technical_knowledge': round(average_score * 1.1, 1),
                    'problem_solving': round(average_score, 1),
                    'confidence': round(average_score * 0.95, 1)
                },
                'strengths': [],
                'weaknesses': [],
                'improvement_suggestions': [],
                'detailed_feedback': f'Overall performance: {average_score:.1f}/100',
                'question_evaluations': detailed_feedback
            }
            
            # Aggregate strengths and weaknesses
            for eval_data in detailed_feedback:
                evaluation = eval_data['evaluation']
                feedback['strengths'].extend(evaluation.get('strengths', []))
                feedback['weaknesses'].extend(evaluation.get('weaknesses', []))
                feedback['improvement_suggestions'].extend(evaluation.get('suggestions', []))
            
            # Remove duplicates
            feedback['strengths'] = list(set(feedback['strengths']))
            feedback['weaknesses'] = list(set(feedback['weaknesses']))
            feedback['improvement_suggestions'] = list(set(feedback['improvement_suggestions']))
            
        except Exception as e:
            app.logger.error(f"Error generating AI feedback: {e}")
            # Fallback feedback
            feedback = {
                'overall_score': 75.0,
                'category_scores': {
                    'communication': 75.0,
                    'technical_knowledge': 75.0,
                    'problem_solving': 75.0,
                    'confidence': 75.0
                },
                'strengths': ['Completed the interview', 'Provided responses'],
                'weaknesses': ['Could provide more detailed answers'],
                'improvement_suggestions': ['Practice more mock interviews', 'Prepare specific examples'],
                'detailed_feedback': 'Interview completed successfully. AI feedback unavailable.',
                'question_evaluations': []
            }
        
        # Update interview with feedback
        cursor.execute("""
            UPDATE mock_interviews 
            SET feedback = %s, score = %s, status = %s, completed_at = %s
            WHERE id = %s
        """, (
            json.dumps(feedback),
            feedback['overall_score'],
            'completed',
            datetime.utcnow(),
            interview_id
        ))
        
        connection.commit()
        cursor.close()
        connection.close()
        
        return jsonify({'feedback': feedback}), 200
        
    except Exception as e:
        app.logger.error(f"Error completing interview: {e}")
        return jsonify({'error': 'Failed to complete interview'}), 500

# Company Applications Management Endpoints
@app.route('/api/company/applications', methods=['GET'])
@token_required
def get_company_applications(current_user_id, current_user_role):
    """Get all job postings with application counts for the company"""
    print(f"🔵 [APPLICATIONS] Getting job postings with application counts for company ID: {current_user_id}")
    
    try:
        if current_user_role != 'company':
            print("❌ [APPLICATIONS] Access denied - not a company user")
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_applications table exists
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        has_applications_table = cursor.fetchone() is not None
        
        if has_applications_table:
            # Get job postings with application counts and latest application date
            query = """
                SELECT 
                    jp.id,
                    jp.title,
                    jp.job_type,
                    jp.location,
                    jp.deadline,
                    jp.status,
                    jp.created_at,
                    COUNT(ja.id) as applications_count,
                    MAX(ja.applied_at) as latest_application,
                    COUNT(CASE WHEN ja.status = 'applied' THEN 1 END) as pending_count,
                    COUNT(CASE WHEN ja.status = 'shortlisted' THEN 1 END) as shortlisted_count,
                    COUNT(CASE WHEN ja.status = 'rejected' THEN 1 END) as rejected_count,
                    COUNT(CASE WHEN ja.status = 'selected' THEN 1 END) as selected_count
                FROM job_postings jp
                LEFT JOIN job_applications ja ON jp.id = ja.job_id
                WHERE jp.company_id = %s AND jp.status IN ('active', 'closed')
                GROUP BY jp.id, jp.title, jp.job_type, jp.location, jp.deadline, jp.status, jp.created_at
                ORDER BY jp.created_at DESC
            """
        else:
            # Fallback query without applications
            query = """
                SELECT 
                    jp.id,
                    jp.title,
                    jp.job_type,
                    jp.location,
                    jp.deadline,
                    jp.status,
                    jp.created_at,
                    0 as applications_count,
                    NULL as latest_application,
                    0 as pending_count,
                    0 as shortlisted_count,
                    0 as rejected_count,
                    0 as selected_count
                FROM job_postings jp
                WHERE jp.company_id = %s AND jp.status IN ('active', 'closed')
                ORDER BY jp.created_at DESC
            """
        
        print(f"🔵 [APPLICATIONS] Executing query for company ID: {current_user_id}")
        cursor.execute(query, (current_user_id,))
        jobs = cursor.fetchall()
        
        print(f"✅ [APPLICATIONS] Found {len(jobs)} job postings")
        
        # Format response to match frontend interface
        formatted_jobs = []
        for job in jobs:
            formatted_jobs.append({
                'id': job['id'],
                'title': job['title'],
                'job_type': job['job_type'],
                'location': job['location'],
                'deadline': job['deadline'].isoformat() if job['deadline'] else None,
                'status': job['status'],
                'created_at': job['created_at'].isoformat() if job['created_at'] else None,
                'applications_count': job['applications_count'] or 0,
                'latest_application': job['latest_application'].isoformat() if job['latest_application'] else None,
                'pending_count': job['pending_count'] or 0,
                'shortlisted_count': job['shortlisted_count'] or 0,
                'rejected_count': job['rejected_count'] or 0,
                'selected_count': job['selected_count'] or 0
            })
        
        cursor.close()
        connection.close()
        
        print(f"🎉 [APPLICATIONS] Successfully returned {len(formatted_jobs)} job postings")
        return jsonify({'jobs': formatted_jobs}), 200
        
    except Exception as e:
        print(f"❌ [APPLICATIONS] Error fetching job postings: {e}")
        app.logger.error(f"Error fetching company job postings for applications: {e}")
        return jsonify({'error': 'Failed to fetch job postings'}), 500

@app.route('/api/company/job/<int:job_id>/applications', methods=['GET'])
@token_required
def get_job_applications_detailed(current_user_id, current_user_role, job_id):
    """Get detailed applications for a specific job"""
    print(f"🔵 [JOB-APPLICATIONS] Getting applications for job {job_id} by company {current_user_id}")
    
    try:
        if current_user_role != 'company':
            print("❌ [JOB-APPLICATIONS] Access denied - not a company user")
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job belongs to company
        cursor.execute("SELECT id, title FROM job_postings WHERE id = %s AND company_id = %s", (job_id, current_user_id))
        job_info = cursor.fetchone()
        
        if not job_info:
            print(f"❌ [JOB-APPLICATIONS] Job {job_id} not found or access denied")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Job not found or access denied'}), 404
        
        # Check if job_applications table exists
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        if not cursor.fetchone():
            print("❌ [JOB-APPLICATIONS] job_applications table does not exist")
            cursor.close()
            connection.close()
            return jsonify({'applications': [], 'job': {'id': job_id, 'title': job_info['title']}}), 200
        
        # Get applications for this specific job with student details
        query = """
            SELECT 
                ja.id,
                ja.student_id,
                ja.status,
                ja.applied_at,
                sd.full_name as student_name,
                sd.prn as student_prn,
                sd.department,
                sd.cgpa,
                sd.resume_url,
                u.email
            FROM job_applications ja
            JOIN users u ON ja.student_id = u.id
            JOIN student_details sd ON u.id = sd.user_id
            WHERE ja.job_id = %s
            ORDER BY ja.applied_at DESC
        """
        
        print(f"🔵 [JOB-APPLICATIONS] Executing query for job ID: {job_id}")
        cursor.execute(query, (job_id,))
        applications = cursor.fetchall()
        
        print(f"✅ [JOB-APPLICATIONS] Found {len(applications)} applications for job {job_id}")
        
        # Format response
        formatted_applications = []
        for app in applications:
            formatted_applications.append({
                'id': app['id'],
                'student_id': app['student_id'],
                'student_name': app['student_name'],
                'student_prn': app['student_prn'],
                'email': app['email'],
                'department': app['department'],
                'cgpa': float(app['cgpa']) if app['cgpa'] else 0.0,
                'status': app['status'],
                'applied_at': app['applied_at'].isoformat() if app['applied_at'] else None,
                'resume_url': app['resume_url']
            })
        
        cursor.close()
        connection.close()
        
        response_data = {
            'applications': formatted_applications,
            'job': {
                'id': job_id,
                'title': job_info['title']
            }
        }
        
        print(f"🎉 [JOB-APPLICATIONS] Successfully returned {len(formatted_applications)} applications for job {job_id}")
        return jsonify(response_data), 200
        
    except Exception as e:
        print(f"❌ [JOB-APPLICATIONS] Error fetching job applications: {e}")
        app.logger.error(f"Error fetching applications for job {job_id}: {e}")
        return jsonify({'error': 'Failed to fetch job applications'}), 500

@app.route('/api/company/application/<int:application_id>/status', methods=['PUT'])
@token_required
def update_application_status(current_user_id, current_user_role, application_id):
    """Update application status (shortlist/reject/select)"""
    print(f"🔵 [APPLICATION-STATUS] Updating application {application_id} for company {current_user_id}")
    
    try:
        if current_user_role != 'company':
            print("❌ [APPLICATION-STATUS] Access denied - not a company user")
            return jsonify({'error': 'Access denied. Company role required.'}), 403
        
        data = request.get_json()
        if not data or 'status' not in data:
            print("❌ [APPLICATION-STATUS] Status not provided in request")
            return jsonify({'error': 'Status is required'}), 400
        
        status = data['status']
        valid_statuses = ['applied', 'shortlisted', 'rejected', 'selected']
        if status not in valid_statuses:
            print(f"❌ [APPLICATION-STATUS] Invalid status: {status}")
            return jsonify({'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_applications table exists
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        if not cursor.fetchone():
            print("❌ [APPLICATION-STATUS] job_applications table does not exist")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Applications system not available'}), 503
        
        # Verify application belongs to company and get details
        verify_query = """
            SELECT ja.id, ja.student_id, ja.job_id, ja.status as current_status,
                   sd.full_name, jp.title as job_title, jp.company_id
            FROM job_applications ja
            JOIN job_postings jp ON ja.job_id = jp.id
            JOIN users u ON ja.student_id = u.id
            JOIN student_details sd ON u.id = sd.user_id
            WHERE ja.id = %s AND jp.company_id = %s
        """
        
        cursor.execute(verify_query, (application_id, current_user_id))
        application_info = cursor.fetchone()
        
        if not application_info:
            print(f"❌ [APPLICATION-STATUS] Application {application_id} not found or access denied")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Application not found or access denied'}), 404
        
        print(f"✅ [APPLICATION-STATUS] Application found: {application_info['full_name']} for {application_info['job_title']}")
        
        # Update application status
        update_query = """
            UPDATE job_applications 
            SET status = %s, updated_at = %s
            WHERE id = %s
        """
        
        cursor.execute(update_query, (status, datetime.utcnow(), application_id))
        
        if cursor.rowcount == 0:
            print(f"❌ [APPLICATION-STATUS] Failed to update application {application_id}")
            cursor.close()
            connection.close()
            return jsonify({'error': 'Failed to update application status'}), 500
        
        connection.commit()
        cursor.close()
        connection.close()
        
        # Create notification for the status change
        try:
            status_messages = {
                'shortlisted': f'You have shortlisted {application_info["full_name"]} for "{application_info["job_title"]}".',
                'rejected': f'You have rejected {application_info["full_name"]} for "{application_info["job_title"]}".',
                'selected': f'You have selected {application_info["full_name"]} for "{application_info["job_title"]}".',
                'applied': f'Application status reset to applied for {application_info["full_name"]}.'
            }
            
            create_notification(
                user_id=current_user_id,
                notification_type=f'application_{status}',
                title=f'Application {status.capitalize()}',
                message=status_messages.get(status, f'Application status updated to {status}.'),
                related_id=application_info['job_id'],
                related_type='job'
            )
        except Exception as notification_error:
            print(f"⚠️ [APPLICATION-STATUS] Failed to create notification: {notification_error}")
            # Don't fail the request if notification fails
        
        print(f"🎉 [APPLICATION-STATUS] Successfully updated application {application_id} to {status}")
        return jsonify({'message': f'Application status updated to {status} successfully'}), 200
        
    except Exception as e:
        print(f"❌ [APPLICATION-STATUS] Error updating application status: {e}")
        app.logger.error(f"Error updating application status: {e}")
        return jsonify({'error': 'Failed to update application status'}), 500

# ================================
# T&P DASHBOARD ENDPOINTS
# ================================

@app.route('/api/tnp/dashboard/stats', methods=['GET'])
@token_required
def get_tnp_dashboard_stats(current_user_id, current_user_role):
    """Get T&P dashboard statistics"""
    print(f"🔵 [TNP-STATS] Getting dashboard stats for TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-STATS] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Initialize stats
        stats = {
            'total_companies': 0,
            'total_students': 0,
            'total_job_postings': 0,
            'active_job_postings': 0,
            'total_applications': 0,
            'placed_students': 0,
            'upcoming_deadlines': 0,
            'recent_registrations': 0
        }
        
        # Get total companies
        cursor.execute("SELECT COUNT(*) as count FROM company_details")
        result = cursor.fetchone()
        stats['total_companies'] = result['count'] if result else 0
        
        # Get total students
        cursor.execute("SELECT COUNT(*) as count FROM student_details")
        result = cursor.fetchone()
        stats['total_students'] = result['count'] if result else 0
        
        # Check if job_postings table exists
        cursor.execute("SHOW TABLES LIKE 'job_postings'")
        if cursor.fetchone():
            # Get total job postings
            cursor.execute("SELECT COUNT(*) as count FROM job_postings")
            result = cursor.fetchone()
            stats['total_job_postings'] = result['count'] if result else 0
            
            # Get active job postings
            cursor.execute("SELECT COUNT(*) as count FROM job_postings WHERE status = 'active'")
            result = cursor.fetchone()
            stats['active_job_postings'] = result['count'] if result else 0
            
            # Get upcoming deadlines (next 7 days)
            cursor.execute("""
                SELECT COUNT(*) as count FROM job_postings 
                WHERE status = 'active' 
                AND deadline BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
            """)
            result = cursor.fetchone()
            stats['upcoming_deadlines'] = result['count'] if result else 0
        
        # Check if job_applications table exists
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        if cursor.fetchone():
            # Get total applications
            cursor.execute("SELECT COUNT(*) as count FROM job_applications")
            result = cursor.fetchone()
            stats['total_applications'] = result['count'] if result else 0
            
            # Get placed students (selected status)
            cursor.execute("SELECT COUNT(DISTINCT student_id) as count FROM job_applications WHERE status = 'selected'")
            result = cursor.fetchone()
            stats['placed_students'] = result['count'] if result else 0
        
        # Get recent registrations (last 30 days)
        cursor.execute("""
            SELECT COUNT(*) as count FROM users 
            WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """)
        result = cursor.fetchone()
        stats['recent_registrations'] = result['count'] if result else 0
        
        cursor.close()
        connection.close()
        
        print(f"✅ [TNP-STATS] Successfully retrieved dashboard stats")
        return jsonify({'stats': stats}), 200
        
    except Exception as e:
        print(f"❌ [TNP-STATS] Error fetching dashboard stats: {e}")
        app.logger.error(f"Error fetching TNP dashboard stats: {e}")
        return jsonify({'error': 'Failed to fetch dashboard statistics'}), 500

@app.route('/api/tnp/jobs', methods=['GET'])
@token_required
def get_all_job_postings(current_user_id, current_user_role):
    """Get all job postings for T&P dashboard"""
    print(f"🔵 [TNP-JOBS] Getting all job postings for TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-JOBS] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_postings table exists
        cursor.execute("SHOW TABLES LIKE 'job_postings'")
        if not cursor.fetchone():
            print("❌ [TNP-JOBS] job_postings table does not exist")
            cursor.close()
            connection.close()
            return jsonify({'jobs': []}), 200
        
        # Check if job_applications table exists for application counts
        cursor.execute("SHOW TABLES LIKE 'job_applications'")
        has_applications_table = cursor.fetchone() is not None
        
        if has_applications_table:
            # Query with application counts
            query = """
                SELECT jp.*, cd.company_name,
                       COUNT(ja.id) as applicants_count,
                       COUNT(CASE WHEN ja.status = 'shortlisted' THEN 1 END) as shortlisted_count,
                       COUNT(CASE WHEN ja.status = 'selected' THEN 1 END) as selected_count,
                       COUNT(CASE WHEN ja.status = 'rejected' THEN 1 END) as rejected_count
                FROM job_postings jp
                JOIN company_details cd ON jp.company_id = cd.user_id
                LEFT JOIN job_applications ja ON jp.id = ja.job_id
                GROUP BY jp.id, jp.title, jp.description, jp.location, jp.job_type, 
                         jp.ctc_stipend, jp.eligible_departments, jp.minimum_cgpa, 
                         jp.passing_year, jp.deadline, jp.status, jp.created_at, jp.updated_at,
                         cd.company_name
                ORDER BY jp.created_at DESC
            """
        else:
            # Query without application counts
            query = """
                SELECT jp.*, cd.company_name,
                       0 as applicants_count,
                       0 as shortlisted_count,
                       0 as selected_count,
                       0 as rejected_count
                FROM job_postings jp
                JOIN company_details cd ON jp.company_id = cd.user_id
                ORDER BY jp.created_at DESC
            """
        
        cursor.execute(query)
        jobs = cursor.fetchall()
        
        # Format the response
        formatted_jobs = []
        for job in jobs:
            # Parse eligible_departments if it's a JSON string
            eligible_departments = job['eligible_departments']
            if isinstance(eligible_departments, str):
                try:
                    import json
                    eligible_departments = json.loads(eligible_departments)
                except:
                    eligible_departments = [eligible_departments] if eligible_departments else []
            
            formatted_job = {
                'id': job['id'],
                'title': job['title'],
                'company_name': job['company_name'],
                'company_id': job['company_id'],
                'description': job['description'],
                'location': job['location'],
                'job_type': job['job_type'],
                'ctc_stipend': job['ctc_stipend'],
                'eligible_departments': eligible_departments,
                'minimum_cgpa': float(job['minimum_cgpa']) if job['minimum_cgpa'] else 0.0,
                'passing_year': job['passing_year'],
                'deadline': job['deadline'].isoformat() if job['deadline'] else None,
                'status': job['status'],
                'created_at': job['created_at'].isoformat() if job['created_at'] else None,
                'updated_at': job['updated_at'].isoformat() if job['updated_at'] else None,
                'applicants_count': job['applicants_count'] or 0,
                'shortlisted_count': job['shortlisted_count'] or 0,
                'selected_count': job['selected_count'] or 0,
                'rejected_count': job['rejected_count'] or 0
            }
            formatted_jobs.append(formatted_job)
        
        cursor.close()
        connection.close()
        
        print(f"✅ [TNP-JOBS] Successfully retrieved {len(formatted_jobs)} job postings")
        return jsonify({'jobs': formatted_jobs}), 200
        
    except Exception as e:
        print(f"❌ [TNP-JOBS] Error fetching job postings: {e}")
        app.logger.error(f"Error fetching job postings for TNP: {e}")
        return jsonify({'error': 'Failed to fetch job postings'}), 500

@app.route('/api/tnp/companies', methods=['GET'])
@token_required
def get_all_companies(current_user_id, current_user_role):
    """Get all companies for T&P dashboard"""
    print(f"🔵 [TNP-COMPANIES] Getting all companies for TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-COMPANIES] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Check if job_postings table exists for job counts
        cursor.execute("SHOW TABLES LIKE 'job_postings'")
        has_job_postings = cursor.fetchone() is not None
        
        if has_job_postings:
            # Query with job posting counts
            query = """
                SELECT cd.*, u.id, u.created_at,
                       COUNT(jp.id) as job_postings_count,
                       COUNT(CASE WHEN jp.status = 'active' THEN 1 END) as active_postings_count
                FROM company_details cd
                JOIN users u ON cd.user_id = u.id
                LEFT JOIN job_postings jp ON cd.user_id = jp.company_id
                GROUP BY cd.user_id, cd.company_name, cd.industry, cd.website, 
                         cd.contact_person_name, cd.contact_email, cd.contact_phone, 
                         cd.address, u.id, u.created_at
                ORDER BY u.created_at DESC
            """
        else:
            # Query without job posting counts
            query = """
                SELECT cd.*, u.id, u.created_at,
                       0 as job_postings_count,
                       0 as active_postings_count
                FROM company_details cd
                JOIN users u ON cd.user_id = u.id
                ORDER BY u.created_at DESC
            """
        
        cursor.execute(query)
        companies = cursor.fetchall()
        
        # Format the response
        formatted_companies = []
        for company in companies:
            formatted_company = {
                'id': company['id'],
                'company_name': company['company_name'],
                'industry': company['industry'],
                'website': company['website'],
                'contact_person_name': company['contact_person_name'],
                'contact_email': company['contact_email'],
                'contact_phone': company['contact_phone'],
                'address': company['address'],
                'created_at': company['created_at'].isoformat() if company['created_at'] else None,
                'job_postings_count': company['job_postings_count'] or 0,
                'active_postings_count': company['active_postings_count'] or 0
            }
            formatted_companies.append(formatted_company)
        
        cursor.close()
        connection.close()
        
        print(f"✅ [TNP-COMPANIES] Successfully retrieved {len(formatted_companies)} companies")
        return jsonify({'companies': formatted_companies}), 200
        
    except Exception as e:
        print(f"❌ [TNP-COMPANIES] Error fetching companies: {e}")
        app.logger.error(f"Error fetching companies for TNP: {e}")
        return jsonify({'error': 'Failed to fetch companies'}), 500

@app.route('/api/tnp/job/<int:job_id>/status', methods=['PATCH'])
@token_required
def update_job_status_tnp(current_user_id, current_user_role, job_id):
    """Update job status (T&P version)"""
    print(f"🔵 [TNP-JOB-STATUS] Updating job {job_id} status by TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-JOB-STATUS] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        data = request.get_json()
        if not data or 'status' not in data:
            return jsonify({'error': 'Status is required'}), 400
        
        status = data['status']
        if status not in ['active', 'closed', 'draft']:
            return jsonify({'error': 'Invalid status. Must be active, closed, or draft'}), 400
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Verify job exists
        cursor.execute("SELECT id, title FROM job_postings WHERE id = %s", (job_id,))
        job = cursor.fetchone()
        if not job:
            cursor.close()
            connection.close()
            return jsonify({'error': 'Job not found'}), 404
        
        # Update status
        cursor.execute("UPDATE job_postings SET status = %s, updated_at = %s WHERE id = %s", 
                      (status, datetime.utcnow(), job_id))
        connection.commit()
        
        cursor.close()
        connection.close()
        
        print(f"✅ [TNP-JOB-STATUS] Successfully updated job {job_id} to {status}")
        return jsonify({'message': f'Job status updated to {status} successfully'}), 200
        
    except Exception as e:
        print(f"❌ [TNP-JOB-STATUS] Error updating job status: {e}")
        app.logger.error(f"Error updating job status for TNP: {e}")
        return jsonify({'error': 'Failed to update job status'}), 500

@app.route('/api/tnp/job/<int:job_id>/applicants', methods=['GET'])
@token_required
def get_job_applicants_tnp(current_user_id, current_user_role, job_id):
    """Get all applicants for a specific job (T&P version)"""
    print(f"🔵 [TNP-JOB-APPLICANTS] Getting applicants for job {job_id} by TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-JOB-APPLICANTS] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # First verify the job exists
        cursor.execute("SELECT id, title, company_name FROM job_postings WHERE id = %s", (job_id,))
        job = cursor.fetchone()
        if not job:
            cursor.close()
            connection.close()
            print(f"❌ [TNP-JOB-APPLICANTS] Job {job_id} not found")
            return jsonify({'error': 'Job not found'}), 404
        
        print(f"✅ [TNP-JOB-APPLICANTS] Job found: {job['title']} by {job['company_name']}")
        
        # Check if there are any applications for this job
        cursor.execute("SELECT COUNT(*) as count FROM job_applications WHERE job_id = %s", (job_id,))
        app_count = cursor.fetchone()['count']
        print(f"📊 [TNP-JOB-APPLICANTS] Found {app_count} applications for job {job_id}")
        
        # Get all applicants for this job with student details
        cursor.execute("""
            SELECT 
                ja.id as application_id,
                ja.student_id,
                ja.status as application_status,
                ja.applied_at,
                sd.prn,
                sd.full_name as student_name,
                u.email,
                sd.department,
                sd.cgpa,
                COALESCE(sd.passing_year, YEAR(CURDATE()) + (4 - COALESCE(sd.year, 1))) as passing_year,
                sd.skills,
                sd.resume_url,
                sd.phone as phone_number,
                sd.address
            FROM job_applications ja
            JOIN student_details sd ON ja.student_id = sd.user_id
            JOIN users u ON ja.student_id = u.id
            WHERE ja.job_id = %s
            ORDER BY ja.applied_at DESC
        """, (job_id,))
        
        applicants = cursor.fetchall()
        
        print(f"🔍 [TNP-JOB-APPLICANTS] Found {len(applicants)} applicants for job {job_id}")
        
        # Format the response
        formatted_applicants = []
        for applicant in applicants:
            # Parse skills if it's a string
            skills = applicant['skills']
            if isinstance(skills, str):
                try:
                    skills = skills.split(',') if skills else []
                except:
                    skills = []
            elif skills is None:
                skills = []
            
            formatted_applicants.append({
                'application_id': applicant['application_id'],
                'student_id': applicant['student_id'],
                'prn': applicant['prn'],
                'student_name': applicant['student_name'],
                'email': applicant['email'],
                'department': applicant['department'] or 'Not specified',
                'cgpa': float(applicant['cgpa']) if applicant['cgpa'] else 0.0,
                'passing_year': applicant['passing_year'] if applicant['passing_year'] else None,
                'skills': skills,
                'resume_url': applicant['resume_url'] or '',
                'phone_number': applicant['phone_number'] or '',
                'address': applicant['address'] or '',
                'application_status': applicant['application_status'],
                'applied_at': applicant['applied_at'].isoformat() if applicant['applied_at'] else None
            })
        
        cursor.close()
        connection.close()
        
        print(f"✅ [TNP-JOB-APPLICANTS] Successfully fetched {len(formatted_applicants)} applicants for job {job_id}")
        return jsonify({
            'job': {
                'id': job['id'],
                'title': job['title'],
                'company_name': job['company_name']
            },
            'applicants': formatted_applicants,
            'total_applicants': len(formatted_applicants)
        }), 200
        
    except Exception as e:
        print(f"❌ [TNP-JOB-APPLICANTS] Error fetching job applicants: {e}")
        app.logger.error(f"Error fetching job applicants for TNP: {e}")
        return jsonify({'error': 'Failed to fetch job applicants'}), 500

@app.route('/api/tnp/job/<int:job_id>/ats/start', methods=['POST'])
@token_required
def start_ats_processing(current_user_id, current_user_role, job_id):
    """Start ATS processing for a specific job (T&P version)"""
    print(f"🚀 [TNP-ATS] Starting ATS processing for job {job_id} by TNP user {current_user_id}")
    
    try:
        if current_user_role != 'tnp':
            print("❌ [TNP-ATS] Access denied - not a TNP user")
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        # Import ATS service (lazy import to avoid startup issues)
        try:
            from ats_system.ats_service import ATSService
        except ImportError as e:
            print(f"❌ [TNP-ATS] ATS system not available: {e}")
            return jsonify({'error': 'ATS system not available. Please install required dependencies.'}), 503
        
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get job details with company information
        cursor.execute("""
            SELECT 
                jp.*,
                cd.company_name
            FROM job_postings jp
            LEFT JOIN company_details cd ON jp.company_id = cd.user_id
            WHERE jp.id = %s
        """, (job_id,))
        
        job_data = cursor.fetchone()
        if not job_data:
            cursor.close()
            connection.close()
            return jsonify({'error': 'Job not found'}), 404
        
        print(f"✅ [TNP-ATS] Job found: {job_data['title']}")
        
        # Get all applicants for this job
        cursor.execute("""
            SELECT 
                ja.id as application_id,
                ja.student_id,
                ja.status as application_status,
                ja.applied_at,
                sd.prn,
                sd.full_name as student_name,
                u.email,
                sd.department,
                sd.cgpa,
                COALESCE(sd.passing_year, YEAR(CURDATE()) + (4 - COALESCE(sd.year, 1))) as passing_year,
                sd.year,
                sd.semester,
                sd.skills,
                sd.resume_url,
                sd.phone as phone_number,
                sd.address
            FROM job_applications ja
            JOIN student_details sd ON ja.student_id = sd.user_id
            JOIN users u ON ja.student_id = u.id
            WHERE ja.job_id = %s
            ORDER BY ja.applied_at DESC
        """, (job_id,))
        
        applicants_data = cursor.fetchall()
        cursor.close()
        connection.close()
        
        print(f"📊 [TNP-ATS] Found {len(applicants_data)} applicants for ATS processing")
        
        if len(applicants_data) == 0:
            return jsonify({
                'message': 'No applicants found for this job',
                'batch_id': None,
                'total_candidates': 0
            }), 200
        
        # Get OpenRouter API key from environment
        import os
        openrouter_api_key = os.getenv('OPENROUTER_API_KEY')
        if not openrouter_api_key:
            print("❌ [TNP-ATS] OpenRouter API key not configured")
            return jsonify({'error': 'ATS system not properly configured. Missing API key.'}), 503
        
        # Initialize ATS service
        ats_service = ATSService(openrouter_api_key)
        
        # Clean up old cache files (older than 7 days)
        ats_service.cleanup_old_cache(7)
        
        # Process applications using ATS
        print(f"🔄 [TNP-ATS] Starting ATS workflow...")
        batch_result = ats_service.process_job_applications_sync(job_data, applicants_data)
        
        # Update application statuses in database
        connection = db_manager.get_connection()
        success = ats_service.update_application_statuses(batch_result, connection)
        connection.close()
        
        if not success:
            print("⚠️ [TNP-ATS] Warning: Failed to update some application statuses")
        
        # Generate summary for response
        ats_summary = ats_service.get_ats_summary(batch_result)
        
        print(f"✅ [TNP-ATS] ATS processing completed for job {job_id}")
        print(f"📈 [TNP-ATS] Results: {batch_result.qualified_candidates}/{batch_result.total_candidates} qualified")
        
        return jsonify({
            'message': 'ATS processing completed successfully',
            'batch_id': batch_result.batch_id,
            'summary': ats_summary
        }), 200
        
    except Exception as e:
        print(f"❌ [TNP-ATS] Error in ATS processing: {e}")
        app.logger.error(f"Error in ATS processing: {e}")
        return jsonify({'error': 'ATS processing failed. Please try again.'}), 500

@app.route('/api/tnp/job/<int:job_id>/ats/results/<batch_id>', methods=['GET'])
@token_required
def get_ats_results(current_user_id, current_user_role, job_id, batch_id):
    """Get detailed ATS results for a specific batch"""
    print(f"📊 [TNP-ATS-RESULTS] Getting ATS results for batch {batch_id}")
    
    try:
        if current_user_role != 'tnp':
            return jsonify({'error': 'Access denied. TNP role required.'}), 403
        
        # Import ATS service
        try:
            from ats_system.ats_service import ATSService
        except ImportError:
            return jsonify({'error': 'ATS system not available'}), 503
        
        # Initialize ATS service (with dummy key for results retrieval)
        ats_service = ATSService("")
        
        # Get results from cache
        batch_result = ats_service.get_ats_results(batch_id)
        if not batch_result:
            return jsonify({'error': 'ATS results not found or expired'}), 404
        
        # Verify job ID matches
        if batch_result.job_id != job_id:
            return jsonify({'error': 'Job ID mismatch'}), 400
        
        # Get detailed results
        detailed_results = ats_service.get_detailed_results(batch_result)
        summary = ats_service.get_ats_summary(batch_result)
        
        return jsonify({
            'batch_id': batch_id,
            'job_id': job_id,
            'summary': summary,
            'detailed_results': detailed_results
        }), 200
        
    except Exception as e:
        print(f"❌ [TNP-ATS-RESULTS] Error getting ATS results: {e}")
        return jsonify({'error': 'Failed to retrieve ATS results'}), 500

if __name__ == '__main__':
    print("🚀 [APP] Starting Student Placement Portal Backend...")
    print("=" * 60)
    
    try:
        # Create tables if they don't exist
        print("🔵 [APP] Initializing database...")
        db_manager.initialize_database()
        print("✅ [APP] Database initialization complete")
        
        # Print configuration
        print(f"🌐 [APP] Server will start on {app.config['HOST']}:{app.config['PORT']}")
        print(f"🔧 [APP] Debug mode: {app.config['DEBUG']}")
        print(f"🗄️  [APP] Database: {app.config['DB_NAME']}")
        print("=" * 60)
        
        # Run the application
        print("🚀 [APP] Starting Flask server...")
        app.run(
            host=app.config['HOST'],
            port=app.config['PORT'],
            debug=app.config['DEBUG']
        )
    except Exception as e:
        print(f"❌ [APP] Failed to start application: {e}")
        raise