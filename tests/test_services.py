import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.services.article_service import article_service
from app.services.llm_service import llm_service
from app.models.article import Article
from app.schemas.article import ArticleCreate, ArticleUpdate


class TestLLMService:
    """Unit tests for LLM service"""
    
    @pytest.mark.asyncio
    async def test_summarize_text_success(self):
        """Test successful LLM API call"""
        with patch('httpx.AsyncClient.post', new_callable=AsyncMock) as mock_post:
            # Mock successful API response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{
                    "message": {
                        "content": "This is a test summary."
                    }
                }]
            }
            mock_response.raise_for_status = MagicMock()
            mock_post.return_value = mock_response
            
            result = await llm_service.summarize_text("Test content")
            
            assert result == "This is a test summary."
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_summarize_text_timeout(self):
        """Test LLM API timeout handling"""
        with patch('httpx.AsyncClient.post', new_callable=AsyncMock) as mock_post:
            import httpx
            mock_post.side_effect = httpx.TimeoutException("Request timeout")
            
            result = await llm_service.summarize_text("Test content")
            
            assert result is None  # Graceful degradation
    
    @pytest.mark.asyncio
    async def test_summarize_text_http_error(self):
        """Test LLM API HTTP error handling"""
        with patch('httpx.AsyncClient.post', new_callable=AsyncMock) as mock_post:
            import httpx
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.text = "Rate limit exceeded"
            mock_post.side_effect = httpx.HTTPStatusError("Rate limit", request=MagicMock(), response=mock_response)
            
            result = await llm_service.summarize_text("Test content")
            
            assert result is None  # Graceful degradation


class TestArticleService:
    """Unit tests for article service business logic"""
    
    @pytest.mark.asyncio
    async def test_create_article_duplicate_url(self, client, test_db):  # ADD test_db fixture
        """Test that duplicate URLs are rejected with 409"""
        from tests.conftest import TestingSessionLocal
        db = TestingSessionLocal()
        
        # Create first article
        article_data = ArticleCreate(
            url="https://example.com/duplicate",
            title="First Article",
            content="This is the first article content."
        )
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            await article_service.create_article(db, article_data)
        
        # Try to create duplicate
        duplicate_data = ArticleCreate(
            url="https://example.com/duplicate",
            title="Duplicate Article",
            content="This should fail due to duplicate URL."
        )
        
        with pytest.raises(HTTPException) as exc_info:
            with patch('app.services.llm_service.llm_service.summarize_text', 
                       new_callable=AsyncMock, return_value="Test summary"):
                await article_service.create_article(db, duplicate_data)
        
        assert exc_info.value.status_code == 409
        db.close()
    
    def test_get_article_not_found(self, test_db):  # ADD test_db fixture
        """Test 404 when article doesn't exist"""
        from tests.conftest import TestingSessionLocal
        db = TestingSessionLocal()
        
        with pytest.raises(HTTPException) as exc_info:
            article_service.get_article(db, article_id=99999)
        
        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()
        db.close()
    
    def test_delete_article_not_found(self, test_db):  # ADD test_db fixture
        """Test 404 when trying to delete non-existent article"""
        from tests.conftest import TestingSessionLocal
        db = TestingSessionLocal()
        
        with pytest.raises(HTTPException) as exc_info:
            article_service.delete_article(db, article_id=99999)
        
        assert exc_info.value.status_code == 404
        db.close()
