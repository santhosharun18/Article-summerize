from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError, OperationalError
import logging

logger = logging.getLogger(__name__)


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Custom handler for Pydantic validation errors (422 Unprocessable Entity)
    
    Provides detailed error messages showing which fields failed validation
    and why, helping API consumers fix their requests.
    """
    logger.warning(f"Validation error on {request.url.path}: {exc.errors()}")
    
    # Convert errors to serializable format
    formatted_errors = []
    for error in exc.errors():
        error_dict = {
            "loc": error.get("loc", []),
            "msg": error.get("msg", ""),
            "type": error.get("type", "")
        }
        # Handle ctx with non-serializable objects
        if "ctx" in error:
            ctx = error["ctx"]
            if isinstance(ctx, dict) and "error" in ctx:
                # Convert error object to string
                error_dict["ctx"] = {"error": str(ctx["error"])}
            else:
                error_dict["ctx"] = str(ctx)
        formatted_errors.append(error_dict)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation error",
            "errors": formatted_errors
        }
    )


async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    """
    Handle database connection/query errors (503 Service Unavailable)
    
    Catches SQLAlchemy errors like connection failures, preventing
    sensitive database error details from being exposed to clients.
    """
    logger.error(f"Database error on {request.url.path}: {str(exc)}")
    
    # Check if it's a connection error specifically
    if isinstance(exc, OperationalError):
        detail = "Database connection failed - service temporarily unavailable"
    else:
        detail = "Database error occurred - please try again later"
    
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": detail,
            "error_type": "database_error"
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    Catch-all handler for unexpected errors (500 Internal Server Error)
    
    Logs full error details for debugging while returning safe
    generic message to clients.
    """
    logger.critical(f"Unhandled exception on {request.url.path}: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error occurred",
            "error_type": "internal_error"
        }
    )
