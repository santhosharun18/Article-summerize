from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.article import Article
from app.schemas.article import ArticleCreate, ArticleUpdate
from app.services.llm_service import llm_service
from typing import Optional, List
from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)


class ArticleService:
    """
    Business logic layer for article operations
    Separates route handlers from database and external API logic
    """
    
    @staticmethod
    async def create_article(db: Session, article_data: ArticleCreate) -> Article:
        """
        Create new article with AI-generated summary
        
        Args:
            db: Database session
            article_data: Validated article creation data
            
        Returns:
            Created article with summary
            
        Raises:
            HTTPException: 409 if URL already exists, 422 for DB errors
        """
        # Check for duplicate URL
        existing = db.query(Article).filter(Article.url == str(article_data.url)).first()
        if existing:
            logger.warning(f"Attempted to create duplicate article: {article_data.url}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Article with URL '{article_data.url}' already exists"
            )
        
        # Generate summary using external LLM API
        logger.info(f"Generating summary for: {article_data.title}")
        summary = await llm_service.summarize_text(article_data.content)
        
        if summary is None:
            logger.warning("LLM API failed - saving article without summary")
        
        # Create database entry
        db_article = Article(
            url=str(article_data.url),
            title=article_data.title,
            content=article_data.content,
            summary=summary  # May be None if LLM failed
        )
        
        try:
            db.add(db_article)
            db.commit()
            db.refresh(db_article)
            logger.info(f"Created article ID {db_article.id}: {db_article.title}")
            return db_article
            
        except IntegrityError as e:
            db.rollback()
            logger.error(f"Database integrity error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Database constraint violation"
            )
    
    @staticmethod
    def get_article(db: Session, article_id: int) -> Article:
        """
        Retrieve article by ID
        
        Args:
            db: Database session
            article_id: Article primary key
            
        Returns:
            Article object
            
        Raises:
            HTTPException: 404 if article not found
        """
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            logger.warning(f"Article ID {article_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with id {article_id} not found"
            )
        return article
    
    @staticmethod
    async def update_article(db: Session, article_id: int, article_data: ArticleUpdate) -> Article:
        """
        Update article and regenerate summary if content changed
        
        Args:
            db: Database session
            article_id: Article to update
            article_data: Fields to update
            
        Returns:
            Updated article
            
        Raises:
            HTTPException: 404 if article not found
        """
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            logger.warning(f"Cannot update - Article ID {article_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with id {article_id} not found"
            )
        
        update_data = article_data.dict(exclude_unset=True)
        
        # Regenerate summary if content changed (external API integration)
        if 'content' in update_data:
            logger.info(f"Content updated for article {article_id} - regenerating summary")
            new_summary = await llm_service.summarize_text(update_data['content'])
            update_data['summary'] = new_summary
        
        # Apply updates
        for key, value in update_data.items():
            setattr(article, key, value)
        
        db.commit()
        db.refresh(article)
        logger.info(f"Updated article ID {article_id}")
        return article
    
    @staticmethod
    def delete_article(db: Session, article_id: int) -> None:
        """
        Delete article by ID
        
        Args:
            db: Database session
            article_id: Article to delete
            
        Raises:
            HTTPException: 404 if article not found
        """
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            logger.warning(f"Cannot delete - Article ID {article_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with id {article_id} not found"
            )
        
        db.delete(article)
        db.commit()
        logger.info(f"Deleted article ID {article_id}: {article.title}")


# Singleton instance
article_service = ArticleService()
