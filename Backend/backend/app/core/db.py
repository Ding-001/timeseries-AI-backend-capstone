from sqlmodel import Session, create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

from app import crud
from app.core.config import settings
from app.models import User, UserCreate

# 优化的数据库引擎配置 - 针对Docker环境调整
engine = create_engine(
    str(settings.SQLALCHEMY_DATABASE_URI),
    poolclass=QueuePool,
    pool_size=10,  # 减少连接池大小，适应容器资源限制
    max_overflow=15,  # 减少最大溢出连接数
    pool_timeout=20,  # 减少获取连接超时时间
    pool_recycle=1800,  # 连接回收时间(30分钟)，避免长连接占用
    pool_pre_ping=True,  # 连接前检查，确保连接有效
    echo=False,  # 生产环境关闭SQL日志
    connect_args={}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# make sure all SQLModel models are imported (app.models) before initializing DB
# otherwise, SQLModel might fail to initialize relationships properly
# for more details: https://github.com/fastapi/full-stack-fastapi-template/issues/28


def init_db(session: Session) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from sqlmodel import SQLModel

    # This works because the models are already imported and registered from app.models
    # SQLModel.metadata.create_all(engine)

    print(f"Initializing database with superuser: {settings.FIRST_SUPERUSER}")
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        print(f"Creating superuser: {settings.FIRST_SUPERUSER}")
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)
        print(f"Superuser created successfully: {user.email}")
    else:
        print(f"Superuser already exists: {user.email}")
