"""
SQL Server database session management
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool, StaticPool
from contextlib import contextmanager
import os
from typing import Generator

from db.models import Base


def get_database_url() -> str:
    """Construct database connection string"""
    # SQL Server LocalDB configuration
    db_type = os.getenv("DB_TYPE", "mssql").lower()
    
    if db_type == "mssql":
        # SQL Server LocalDB (default)
        server = os.getenv("DB_SERVER", "(LocalDB)\\MSSQLLocalDB")
        database = os.getenv("DB_NAME", "VO")
        driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
        
        # SQL Server LocalDB connection string (Windows Authentication)
        connection_string = (
            f"mssql+pyodbc://{server}/{database}"
            f"?driver={driver.replace(' ', '+')}"
            f"&TrustServerCertificate=yes"
        )
        
        return connection_string
    else:
        # SQLite fallback
        db_path = os.getenv("DB_PATH", "vulnerability_db.db")
        return f"sqlite:///{db_path}"


# Create engine with appropriate configuration
db_url = get_database_url()
db_type = os.getenv("DB_TYPE", "mssql").lower()

# For SQL Server, use QueuePool; for SQLite use StaticPool
if db_type == "mssql":
    engine = create_engine(
        db_url,
        poolclass=QueuePool,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,  # Verify connections before using
        echo=os.getenv("DB_ECHO", "false").lower() == "true"
    )
else:
    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=os.getenv("DB_ECHO", "false").lower() == "true"
    )

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """Context manager for database sessions"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_db_session() -> Session:
    """Get a database session (use with get_db() context manager)"""
    return SessionLocal()
