from pydantic import BaseModel, HttpUrl, Field, field_validator
from datetime import datetime
from typing import Optional


class ArticleCreate(BaseModel):
    """Schema for creating new articles"""
    url: HttpUrl = Field(..., description="URL of the article to summarize")
    title: str = Field(..., min_length=1, max_length=500, description="Article title")
    content: str = Field(..., min_length=10, max_length=50000, description="Full article text")
    
    @field_validator('content')
    @classmethod
    def content_must_have_substance(cls, v: str) -> str:
        """Custom validation: ensure content isn't just whitespace"""
        if len(v.strip()) < 10:
            raise ValueError('Content must be at least 10 characters after removing whitespace')
        return v.strip()
    
    @field_validator('title')
    @classmethod
    def title_must_not_be_empty(cls, v: str) -> str:
        """Ensure title isn't just whitespace"""
        if not v.strip():
            raise ValueError('Title cannot be empty or whitespace only')
        return v.strip()


class ArticleUpdate(BaseModel):
    """Schema for updating existing articles - all fields optional"""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    content: Optional[str] = Field(None, min_length=10, max_length=50000)
    
    @field_validator('content')
    @classmethod
    def content_must_have_substance(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) < 10:
            raise ValueError('Content must be at least 10 characters')
        return v.strip() if v else None
    
    @field_validator('title')
    @classmethod
    def title_must_not_be_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip() if v else None


class ArticleResponse(BaseModel):
    """Schema for API responses"""
    id: int
    url: str
    title: str
    content: str
    summary: Optional[str] = Field(None, description="AI-generated summary (may be null if LLM failed)")
    created_at: datetime
    updated_at: Optional[datetime]
    
    model_config = {"from_attributes": True}  # Pydantic v2 style
