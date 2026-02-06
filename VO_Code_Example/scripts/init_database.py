"""
Initialize SQL Server LocalDB and create tables
"""
import os
import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.session import engine, init_db
from db.models import Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_database():
    """Create the VO database if it doesn't exist"""
    try:
        from sqlalchemy import text, create_engine as create_temp_engine
        
        # Connect to LocalDB master database to create VO database
        logger.info("Connecting to SQL Server LocalDB...")
        master_connection = (
            "mssql+pyodbc://(LocalDB)\\MSSQLLocalDB/master"
            "?driver=ODBC+Driver+17+for+SQL+Server"
            "&TrustServerCertificate=yes"
        )
        
        temp_engine = create_temp_engine(master_connection)
        
        with temp_engine.connect() as conn:
            # Check if database exists
            result = conn.execute(
                text("SELECT name FROM sys.databases WHERE name = 'VO'")
            )
            
            if not result.fetchone():
                logger.info("Creating database 'VO'...")
                conn.execute(text("CREATE DATABASE VO"))
                conn.commit()
                logger.info("✓ Database 'VO' created successfully")
            else:
                logger.info("✓ Database 'VO' already exists")
        
        temp_engine.dispose()
        
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        raise


def init_tables():
    """Create all tables in VO database"""
    try:
        logger.info("Initializing database tables...")
        init_db()
        logger.info("✓ All tables created successfully")
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logger.info(f"✓ Created {len(tables)} tables:")
        for table in tables:
            logger.info(f"  • {table}")
            
    except Exception as e:
        logger.error(f"Error initializing tables: {e}")
        raise


def main():
    """Main initialization function"""
    logger.info("=" * 60)
    logger.info("SQL Server LocalDB Initialization")
    logger.info("=" * 60)
    logger.info(f"Server: (LocalDB)\\MSSQLLocalDB")
    logger.info(f"Database: VO")
    logger.info("=" * 60)
    
    try:
        # Create database if needed
        create_database()
        
        # Create tables
        init_tables()
        
        logger.info("=" * 60)
        logger.info("✓ Initialization completed successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
