"""Database configuration for TopicLab-Agent

Supports both SQLite (local) and PostgreSQL (remote) databases.
- SQLite: Default, stores data locally in data/topiclab.db
- PostgreSQL: Configured via PGDATABASE_URL environment variable
"""
import os
import time
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError
import logging

logger = logging.getLogger(__name__)

# Default local database path
DEFAULT_DB_DIR = "data"
DEFAULT_DB_NAME = "topiclab.db"

MAX_RETRY_TIME = 20  # Max retry time for PostgreSQL connection (seconds)

# Load environment variables from .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def get_db_url() -> str:
    """
    Build database URL from environment or use local SQLite.
    
    Priority:
    1. DATABASE_URL environment variable (explicit config)
    2. PGDATABASE_URL environment variable (PostgreSQL)
    3. Local SQLite database (default)
    
    To use PostgreSQL, set USE_POSTGRES=true or DATABASE_URL explicitly.
    
    Returns:
        Database URL string
    """
    # Check for explicit DATABASE_URL first
    url = os.getenv("DATABASE_URL") or ""
    if url:
        logger.info("Using DATABASE_URL from environment")
        return url
    
    # Check if user explicitly wants PostgreSQL
    use_postgres = os.getenv("USE_POSTGRES", "").lower() in ("true", "1", "yes")
    
    if use_postgres:
        # Check for PostgreSQL URL
        url = os.getenv("PGDATABASE_URL") or ""
        if url:
            logger.info("Using PGDATABASE_URL for PostgreSQL connection")
            return url
        
        # Try to get from workload identity (cloud environment)
        try:
            from coze_workload_identity import Client
            client = Client()
            env_vars = client.get_project_env_vars()
            client.close()
            for env_var in env_vars:
                if env_var.key == "PGDATABASE_URL":
                    url = env_var.value.replace("'", "'\\''")
                    logger.info("Using PGDATABASE_URL from workload identity")
                    return url
        except Exception:
            pass  # Not in cloud environment
    
    # Default to local SQLite
    # Use absolute path based on COZE_WORKSPACE_PATH or current directory
    workspace_path = os.getenv("COZE_WORKSPACE_PATH", str(Path.cwd()))
    db_dir = Path(workspace_path) / DEFAULT_DB_DIR
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / DEFAULT_DB_NAME
    url = f"sqlite:///{db_path}"
    logger.info(f"Using local SQLite database: {db_path}")
    return url


def is_sqlite(url: str) -> bool:
    """Check if the database URL is SQLite."""
    return url.startswith("sqlite://")


_engine = None
_SessionLocal = None


def _create_engine_with_retry():
    """
    Create database engine with retry logic for PostgreSQL.
    For SQLite, no retry is needed.
    """
    url = get_db_url()
    
    if is_sqlite(url):
        # SQLite configuration
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},  # SQLite specific
            echo=False,  # Set to True for SQL debugging
        )
        logger.info("SQLite engine created successfully")
        return engine
    
    # PostgreSQL configuration
    if url is None or url == "":
        logger.error("Database URL is not set")
        raise ValueError("Database URL is not set")
    
    size = 10
    overflow = 10
    recycle = 1800
    timeout = 30
    
    # Add connection arguments for PostgreSQL (disable SSL and channel binding for compatibility)
    connect_args = {
        "sslmode": "disable",
        "channel_binding": "disable",
    }
    
    engine = create_engine(
        url,
        pool_size=size,
        max_overflow=overflow,
        pool_pre_ping=True,
        pool_recycle=recycle,
        pool_timeout=timeout,
        connect_args=connect_args,
    )
    
    # Verify connection with retry
    start_time = time.time()
    last_error = None
    while time.time() - start_time < MAX_RETRY_TIME:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("PostgreSQL connection established successfully")
            return engine
        except OperationalError as e:
            last_error = e
            elapsed = time.time() - start_time
            logger.warning(f"Database connection failed, retrying... (elapsed: {elapsed:.1f}s)")
            time.sleep(min(1, MAX_RETRY_TIME - elapsed))
    
    logger.error(f"Database connection failed after {MAX_RETRY_TIME}s: {last_error}")
    raise last_error  # pyright: ignore [reportGeneralTypeIssues]


def get_engine():
    """Get the database engine singleton."""
    global _engine
    if _engine is None:
        _engine = _create_engine_with_retry()
    return _engine


def get_sessionmaker():
    """Get the session maker singleton."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def get_session():
    """Get a new database session."""
    return get_sessionmaker()()


def get_db_path() -> str:
    """Get the local database file path (for SQLite)."""
    return str(Path(DEFAULT_DB_DIR) / DEFAULT_DB_NAME)


__all__ = [
    "get_db_url",
    "get_engine",
    "get_sessionmaker",
    "get_session",
    "get_db_path",
    "is_sqlite",
]
