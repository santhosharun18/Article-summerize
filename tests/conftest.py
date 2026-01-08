import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db

# Use SQLite in-memory database for fast testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Required for SQLite
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def test_db():
    """
    Create fresh database tables for each test
    Ensures test isolation - no test affects another
    """
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db):
    """
    FastAPI TestClient with dependency override for database
    
    - Overrides get_db() to use test database instead of real PostgreSQL
    - Automatically cleans up after each test
    """
    def override_get_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def sample_article_data():
    """Sample article data for testing"""
    return {
        "url": "https://example.com/test-article",
        "title": "Test Article Title",
        "content": "This is a test article content with enough characters to pass validation."
    }


@pytest.fixture
def sample_article_data_2():
    """Second sample for testing multiple articles"""
    return {
        "url": "https://example.com/another-article",
        "title": "Another Test Article",
        "content": "Different content for the second test article with sufficient length."
    }
