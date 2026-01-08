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
    
    update_data = article_data.model_dump(exclude_unset=True)  # CHANGE FROM .dict() to .model_dump()
    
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
