import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Base directory of the application
BASE_DIR = Path(__file__).resolve().parent

# Create necessary directories
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'models', 'saved_models'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'static', 'exports'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)

class Config:
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-for-expense-tracker')
    DEBUG = os.getenv('FLASK_DEBUG', 'True') == 'True'
    
    # Database Configuration - Using SQLite
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'app.db')
    SQLALCHEMY_ENGINE_OPTIONS = {
        'connect_args': {'check_same_thread': False}
    }
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # Set to True for SQL query logging
    
    # Application Settings
    APP_NAME = "AI-Powered Expense Tracker"
    VERSION = "1.0.0"
    
    # File Upload Settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
    
    # Session Configuration
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'False') == 'True'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Security Headers
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = 'SAMEORIGIN'
    
    # Budget & Expense Settings
    CATEGORIES = ['Food', 'Travel', 'Shopping', 'Bills', 'Other']
    CURRENCY = '₹'  # Indian Rupee symbol
    
    # Risk Levels for ML Predictions
    RISK_LEVELS = {
        'low': {
            'min': 0,
            'max': 69,
            'color': 'success',
            'icon': 'check-circle'
        },
        'medium': {
            'min': 70,
            'max': 130,
            'color': 'warning',
            'icon': 'exclamation-triangle'
        },
        'high': {
            'min': 131,
            'max': float('inf'),
            'color': 'danger',
            'icon': 'exclamation-circle'
        }
    }
    
    # ML Model Settings
    ML_MODEL_PATHS = {
        'risk_classifier': os.path.join(BASE_DIR, 'models', 'saved_models', 'risk_classifier.joblib'),
        'expense_regressor': os.path.join(BASE_DIR, 'models', 'saved_models', 'expense_regressor.joblib'),
        'feature_scaler': os.path.join(BASE_DIR, 'models', 'saved_models', 'feature_scaler.joblib')
    }
    
    # Synthetic Data Generation
    SYNTHETIC_DATA_PATH = os.path.join(BASE_DIR, 'data', 'synthetic_expenses.csv')
    SYNTHETIC_DATA_DAYS = 180  # 6 months of synthetic data
    
    # Default Budget Settings (percentage of total budget)
    DEFAULT_BUDGET_ALLOCATION = {
        'Food': 0.35,
        'Travel': 0.25,
        'Shopping': 0.20,
        'Bills': 0.15,
        'Other': 0.05
    }
    
    # Date & Time Settings
    DATE_FORMAT = '%Y-%m-%d'
    MONTH_FORMAT = '%Y-%m'
    TIMEZONE = 'Asia/Kolkata'
    
    # Pagination
    ITEMS_PER_PAGE = 10
    
    # API Settings
    API_PREFIX = '/api/v1'
    DEFAULT_PAGE_SIZE = 20
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.path.join(BASE_DIR, 'logs', 'app.log')
    
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)
    
    @staticmethod
    def init_app(app):
        # Configure logging
        import logging
        from logging.handlers import RotatingFileHandler
        
        # Create file handler
        file_handler = RotatingFileHandler(
            Config.LOG_FILE,
            maxBytes=10240,
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(getattr(logging, Config.LOG_LEVEL))
        
        # Add handler to app logger
        app.logger.addHandler(file_handler)
        app.logger.setLevel(getattr(logging, Config.LOG_LEVEL))
        app.logger.info('Expense Tracker starting up...')


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True
    LOG_LEVEL = 'DEBUG'


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(Config):
    DEBUG = False
    LOG_LEVEL = 'WARNING'
    SESSION_COOKIE_SECURE = True
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # Log to syslog in production
        import logging
        from logging.handlers import SysLogHandler
        syslog_handler = SysLogHandler()
        syslog_handler.setLevel(logging.WARNING)
        app.logger.addHandler(syslog_handler)


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

# Set the current configuration based on environment
current_env = os.getenv('FLASK_ENV', 'development')
CurrentConfig = config.get(current_env, 'development')
