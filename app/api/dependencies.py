from fastapi import Header, HTTPException, status
from typing import Optional


async def verify_api_key(x_api_key: Optional[str] = Header(None)) -> None:
    """
    Optional: Custom dependency for API key validation
    Currently not enforced (as per assessment assumptions)
    Can be activated later by adding to endpoint dependencies
    """
    # Placeholder for future authentication
    pass


def get_current_user():
    """
    Placeholder for user authentication
    Assessment focuses on architecture, not auth implementation
    """
    pass
