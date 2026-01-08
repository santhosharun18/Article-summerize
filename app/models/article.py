from sqlalchemy import Column, Integer, String, Text, DateTime, Index
from sqlalchemy.sql import func
from app.database import Base


class Article(Base):
    """
    Article database model
    Stores article metadata and AI-generated summaries
    """
    __tablename__ = "articles"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)  # Can be None if LLM fails
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Additional indexes for query optimization
    __table_args__ = (
        Index('idx_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Article(id={self.id}, title='{self.title}')>"
