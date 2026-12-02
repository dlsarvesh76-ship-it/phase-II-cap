"""
Application Configuration Module.
Loads environment variables securely and exposes environment-specific configuration classes.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / '.env'

def _load_env_file(filepath):
    """Fallback .env parser if python-dotenv is not installed."""
    if not os.path.exists(filepath):
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=filepath)
    except ImportError:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, val = line.split('=', 1)
                    key = key.strip()
                    val = val.strip().strip("'\"")
                    if key not in os.environ:
                        os.environ[key] = val

_load_env_file(ENV_PATH)


class Config:
    """Base application configuration."""
    SECRET_KEY = os.getenv('SECRET_KEY', 'default_academic_banking_secret_key_2026')
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    DEBUG = os.getenv('FLASK_DEBUG', '1') == '1'

    # Database Engine Selection ('mongodb' or 'mysql')
    DB_ENGINE = os.getenv('DB_ENGINE', 'mongodb').lower()

    # MongoDB Settings
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    MONGO_DB = os.getenv('MONGO_DB', 'banking_policy_db')

    # Database Connection Parameters (Supports both DATABASE_* and MYSQL_* conventions)
    DATABASE_HOST = os.getenv('DATABASE_HOST') or os.getenv('MYSQL_HOST', 'localhost')
    DATABASE_PORT = int(os.getenv('DATABASE_PORT') or os.getenv('MYSQL_PORT', 3306))
    DATABASE_USER = os.getenv('DATABASE_USER') or os.getenv('MYSQL_USER', 'root')
    DATABASE_PASSWORD = os.getenv('DATABASE_PASSWORD') or os.getenv('MYSQL_PASSWORD', 'root')
    DATABASE_NAME = os.getenv('DATABASE_NAME') or os.getenv('MYSQL_DB', 'banking_policy_db')

    # Aliases for backward compatibility
    MYSQL_HOST = DATABASE_HOST
    MYSQL_PORT = DATABASE_PORT
    MYSQL_USER = DATABASE_USER
    MYSQL_PASSWORD = DATABASE_PASSWORD
    MYSQL_DB = DATABASE_NAME

    # Security & Tokens
    JWT_EXPIRATION_HOURS = int(os.getenv('JWT_EXPIRATION_HOURS', 24))

    # AI Integration (Supports both AI_API_KEY and GEMINI_API_KEY)
    AI_API_KEY = os.getenv('AI_API_KEY') or os.getenv('GEMINI_API_KEY', '')
    GEMINI_API_KEY = AI_API_KEY

    # CORS Settings
    CORS_ORIGINS = ['http://localhost:3000', 'http://127.0.0.1:3000', 'http://localhost:5000', 'http://127.0.0.1:5000', '*']


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    DATABASE_NAME = os.getenv('DATABASE_TEST_NAME', 'banking_policy_test_db')
    MYSQL_DB = DATABASE_NAME


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}

def get_config():
    env_name = os.getenv('FLASK_ENV', 'development')
    return config_by_name.get(env_name, DevelopmentConfig)
