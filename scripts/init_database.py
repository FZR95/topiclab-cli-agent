"""Database initialization script"""
import sys
import os
import logging

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Force SQLite by default (unless USE_POSTGRES is set)
if not os.getenv('USE_POSTGRES') and not os.getenv('DATABASE_URL'):
    os.environ.pop('PGDATABASE_URL', None)

from sqlalchemy import text
from storage.database.db import get_engine, is_sqlite, get_db_path
from storage.database.models.request_log import RequestLog
from storage.database.shared.model import Base

logger = logging.getLogger(__name__)


def init_database():
    """
    Initialize database tables
    
    Creates all necessary tables if they don't exist.
    """
    try:
        engine = get_engine()
        
        # Create tables
        from storage.database.shared.model import Base
        
        # Import all models to ensure they are registered
        from storage.database.models import RequestLog
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("Database tables created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return False


def verify_database_connection():
    """
    Verify database connection is working
    
    Returns:
        True if connection is successful, False otherwise
    """
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection verified successfully")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


if __name__ == "__main__":
    # Run initialization
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 60)
    print("Initializing Database")
    print("=" * 60)
    
    # Show database info
    from storage.database.db import get_db_url
    db_url = get_db_url()
    if is_sqlite(db_url):
        print(f"Database Type: SQLite (Local)")
        print(f"Database Path: {get_db_path()}")
    else:
        print(f"Database Type: PostgreSQL (Remote)")
        # Don't print full URL for security
        print(f"Database Host: {db_url.split('@')[1].split('/')[0] if '@' in db_url else 'unknown'}")
    
    print("-" * 60)
    
    if verify_database_connection():
        print("✅ Database connection successful")
        
        if init_database():
            print("✅ Database tables created successfully")
        else:
            print("❌ Failed to create database tables")
    else:
        print("❌ Database connection failed")
