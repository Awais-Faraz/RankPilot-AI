
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import DATABASE_URL


# SQLite connection configuration
connect_args = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args = {
        "check_same_thread": False
    }


# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)


# Database session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# Base class for database models
Base = declarative_base()


def get_db():
    """
    Provide a database session to API endpoints.
    Automatically close the session after use.
    """
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def init_db():
    """
    Import models and create all registered database tables.
    """
    from app.models import audit

    Base.metadata.create_all(bind=engine)