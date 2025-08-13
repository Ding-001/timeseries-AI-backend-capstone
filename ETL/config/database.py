"""
database configuration and connection management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import logging
from .settings import settings

logger = logging.getLogger(__name__)

# database engine
engine = create_engine(
    settings.DATABASE_URL,
    poolclass=StaticPool,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False
)

# session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# data model base class
Base = declarative_base()


class DatabaseConfig:
    """database configuration management"""
    
    @staticmethod
    def get_db():
        """get database session"""
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    @staticmethod
    def create_tables():
        """create database tables"""
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("database tables created successfully")
        except Exception as e:
            logger.error(f"failed to create database tables: {e}")
            raise
    
    @staticmethod
    def test_connection():
        """test database connection"""
        try:
            with engine.connect() as conn:
                result = conn.execute("SELECT 1")
                return result.fetchone() is not None
        except Exception as e:
            logger.error(f"failed to test database connection: {e}")
            return False


database_config = DatabaseConfig()