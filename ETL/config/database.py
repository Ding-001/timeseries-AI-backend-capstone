"""
数据库配置和连接管理
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import logging
from .settings import settings

logger = logging.getLogger(__name__)

# 数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    poolclass=StaticPool,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False
)

# 会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 数据模型基类
Base = declarative_base()


class DatabaseConfig:
    """数据库配置管理"""
    
    @staticmethod
    def get_db():
        """获取数据库会话"""
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    @staticmethod
    def create_tables():
        """创建数据库表"""
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("数据库表创建成功")
        except Exception as e:
            logger.error(f"数据库表创建失败: {e}")
            raise
    
    @staticmethod
    def test_connection():
        """测试数据库连接"""
        try:
            with engine.connect() as conn:
                result = conn.execute("SELECT 1")
                return result.fetchone() is not None
        except Exception as e:
            logger.error(f"数据库连接测试失败: {e}")
            return False


database_config = DatabaseConfig()