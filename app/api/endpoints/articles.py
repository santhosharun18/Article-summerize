from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas.article import ArticleCreate, ArticleUpdate, ArticleResponse
from app.services.article_service import article_service

# Create router with prefix and tags for Swagger documentation
router = APIRouter(prefix="/articles", tags=["articles"])


@router.post(
    "/",
    response_model=ArticleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new article with AI summary",
    description="Submit an article URL, title, and content. The system will automatically generate an AI-powered summary using Groq LLM."
)
async def create_article(
    article: ArticleCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new article with AI-generated summary.
    
    - **url**: Unique article URL (must not exist in database)
    - **title**: Article title (1-500 characters)
    - **content**: Full article text (10-50,000 characters, will be summarized by AI)
    
    **External API Integration**: This endpoint calls Groq LLM API to generate a summary.
    If the external API fails, the article is still saved with summary=null (graceful degradation).
    
    **Returns**: Complete article object with generated summary and metadata.
    """
    return await article_service.create_article(db, article)


@router.get(
    "/{article_id}",
    response_model=ArticleResponse,
    summary="Retrieve a specific article",
    description="Get full details of an article including its AI-generated summary."
)
def get_article(
    article_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve a specific article by ID.
    
    - **article_id**: Primary key of the article
    
    **Returns**: Complete article object with all fields.
    
    **Raises**: 404 if article does not exist.
    """
    return article_service.get_article(db, article_id)


@router.put(
    "/{article_id}",
    response_model=ArticleResponse,
    summary="Update an existing article",
    description="Update article title and/or content. If content is modified, the AI summary will be automatically regenerated."
)
async def update_article(
    article_id: int,
    article: ArticleUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing article.
    
    - **article_id**: Primary key of the article to update
    - **title**: (Optional) New article title
    - **content**: (Optional) New article content
    
    **External API Integration**: If content is updated, this endpoint calls Groq LLM API 
    to regenerate the summary with the new content.
    
    **Returns**: Updated article object with new summary (if content changed).
    
    **Raises**: 404 if article does not exist.
    """
    return await article_service.update_article(db, article_id, article)


@router.delete(
    "/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an article",
    description="Permanently remove an article from the database."
)
def delete_article(
    article_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete an article permanently.
    
    - **article_id**: Primary key of the article to delete
    
    **Returns**: No content (204 status code).
    
    **Raises**: 404 if article does not exist.
    """
    article_service.delete_article(db, article_id)
    return None  # FastAPI automatically returns 204 No Content
