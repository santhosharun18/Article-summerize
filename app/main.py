from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
import logging
import sys

from app.database import engine, Base
from app.api.endpoints import articles
from app.middleware.error_handler import (
    validation_exception_handler,
    database_exception_handler,
    general_exception_handler
)
from app.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

settings = get_settings()

# Create database tables on startup
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.error(f"Failed to create database tables: {str(e)}")
    # Don't crash app - let it start so health check can report status

# Initialize FastAPI application
app = FastAPI(
    title="Article Summarizer API",
    description="""
    **AI-Powered Article Summarization Service**
    
    This REST API service bridges a PostgreSQL database with Groq LLM API to provide
    automatic article summarization capabilities.
    
    ## Features
    * 📝 **CRUD Operations**: Complete article management (Create, Read, Update, Delete)
    * 🤖 **AI Summarization**: Automatic summary generation using Groq LLM
    * 💾 **PostgreSQL Storage**: Persistent storage with proper indexing
    * ✅ **Strict Validation**: Pydantic models ensure data integrity
    * 🛡️ **Error Handling**: Graceful degradation and comprehensive error responses
    
    ## External API Integration
    - POST and PUT endpoints integrate with Groq LLM API for text summarization
    - Resilient design: Articles are saved even if LLM API fails
    
    ## Tech Stack
    - **Framework**: FastAPI
    - **Database**: PostgreSQL with SQLAlchemy ORM
    - **Validation**: Pydantic v2
    - **External API**: Groq LLM (llama-3.1-8b-instant)
    """,
    version="1.0.0",
    contact={
        "name": "Developer",
        "email": "developer@example.com"
    },
    license_info={
        "name": "MIT"
    }
)

# Register global exception handlers
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(SQLAlchemyError, database_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Include API routers
app.include_router(articles.router)


@app.get(
    "/",
    tags=["root"],
    summary="Root endpoint",
    description="Welcome message and API information"
)
async def root():
    """Root endpoint - provides API information"""
    return {
        "message": "Welcome to Article Summarizer API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get(
    "/health",
    tags=["monitoring"],
    summary="Health check endpoint",
    description="Check if the API is running and can connect to the database"
)
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    
    Returns service status and database connectivity.
    """
    try:
        # Test database connection
        from app.database import SessionLocal
        from sqlalchemy import text  # ADD THIS IMPORT
        db = SessionLocal()
        db.execute(text("SELECT 1"))  # CHANGE THIS LINE - wrap in text()
        db.close()
        db_status = "connected"
    except Exception as e:
        logger.error(f"Health check - Database error: {str(e)}")
        db_status = "disconnected"
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": db_status,
                "error": "Database connection failed"
            }
        )
    
    return {
        "status": "healthy",
        "database": db_status,
        "environment": settings.environment
    }



@app.on_event("startup")
async def startup_event():
    """Log startup information"""
    logger.info("=" * 50)
    logger.info("Article Summarizer API Starting")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Database: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'configured'}")
    logger.info("Swagger UI available at: /docs")
    logger.info("ReDoc available at: /redoc")
    logger.info("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Article Summarizer API Shutting Down")
