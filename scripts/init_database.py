"""Database initialization script"""
import sys
import os
import logging

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from sqlalchemy import text
from storage.database.db import get_engine
from storage.database.models.request_log import RequestLog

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
    
    print("Initializing database...")
    
    if verify_database_connection():
        print("✅ Database connection successful")
        
        if init_database():
            print("✅ Database tables created successfully")
        else:
            print("❌ Failed to create database tables")
    else:
        print("❌ Database connection failed")
