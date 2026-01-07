"""
Configuration settings for the Flask application
"""

import os
from datetime import timedelta

class Config:
    """Base configuration class"""
    
    # Flask Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    HOST = os.environ.get('FLASK_HOST', '127.0.0.1')
    PORT = int(os.environ.get('FLASK_PORT', 5000))
    
    # JWT Settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # Database Settings
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_NAME = os.environ.get('DB_NAME', 'nexus')
    
    # Database Connection Pool Settings
    DB_POOL_NAME = 'student_portal_pool'
    DB_POOL_SIZE = int(os.environ.get('DB_POOL_SIZE', 5))
    DB_POOL_RESET_SESSION = True
    DB_POOL_AUTOCOMMIT = False
    
    # CORS Settings
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:4200').split(',')
    
    # File Upload Settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}
    
    # Email Settings (for future use)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    
    # Security Settings
    PASSWORD_MIN_LENGTH = 6
    PASSWORD_MAX_LENGTH = 128
    PRN_MIN_LENGTH = 8
    PRN_MAX_LENGTH = 12
    
    # Rate Limiting (requests per minute)
    RATE_LIMIT_LOGIN = int(os.environ.get('RATE_LIMIT_LOGIN', 5))
    RATE_LIMIT_SIGNUP = int(os.environ.get('RATE_LIMIT_SIGNUP', 3))
    RATE_LIMIT_GENERAL = int(os.environ.get('RATE_LIMIT_GENERAL', 100))

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    DB_HOST = 'localhost'
    DB_USER = 'root'
    DB_PASSWORD = ''

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    # Override with production database settings
    DB_HOST = os.environ.get('PROD_DB_HOST')
    DB_USER = os.environ.get('PROD_DB_USER')
    DB_PASSWORD = os.environ.get('PROD_DB_PASSWORD')
    DB_NAME = os.environ.get('PROD_DB_NAME', 'nexus')

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DB_NAME = 'nexus_test'

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}