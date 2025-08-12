from sqlmodel import Session, create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import logging

from app import crud
from app.core.config import settings
from app.models import User, UserCreate

# configure logger
logger = logging.getLogger(__name__)

# optimized database engine configuration - adjusted for Docker environment
engine = create_engine(
    str(settings.SQLALCHEMY_DATABASE_URI),
    poolclass=QueuePool,
    pool_size=10,  # reduce connection pool size to adapt to container resource limits
    max_overflow=15,  # reduce maximum overflow connections
    pool_timeout=20,  # reduce connection acquisition timeout
    # connection recycle time (30 minutes), avoid long connection occupation
    pool_recycle=1800,
    pool_pre_ping=True,  # pre-connection check to ensure connection validity
    echo=False,  # close SQL logging in production environment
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

    logger.info(
        f"Initializing database with superuser: {settings.FIRST_SUPERUSER}")
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        logger.info(f"Creating superuser: {settings.FIRST_SUPERUSER}")
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)
        logger.info(f"Superuser created successfully: {user.email}")
    else:
        logger.info(f"Superuser already exists: {user.email}")
