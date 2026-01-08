from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base  # CHANGE THIS LINE
from app.config import get_settings

settings = get_settings()

# Create database engine with connection pooling
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # Verify connections before using
    pool_size=10,
    max_overflow=20
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()  # This is now correct


def get_db():
    """
    Dependency function for FastAPI to inject database sessions
    Automatically closes connection after request
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
