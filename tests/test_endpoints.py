import pytest
from unittest.mock import patch, AsyncMock


class TestArticleEndpoints:
    """Integration tests for all 4 API endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns API information"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "docs" in data
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "database" in data


class TestCreateArticle:
    """Test POST /articles/ endpoint"""
    
    def test_create_article_success(self, client, sample_article_data):
        """Test successful article creation with LLM summary"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="AI-generated test summary"):
            response = client.post("/articles/", json=sample_article_data)
            
            assert response.status_code == 201
            data = response.json()
            assert data["title"] == sample_article_data["title"]
            assert data["url"] == sample_article_data["url"]
            assert data["content"] == sample_article_data["content"]
            assert data["summary"] == "AI-generated test summary"
            assert "id" in data
            assert "created_at" in data
    
    def test_create_article_llm_failure(self, client):
        """Test article creation when LLM API fails (graceful degradation)"""
        article_data = {
            "url": "https://example.com/llm-fail-test",
            "title": "LLM Failure Test",
            "content": "This article should be saved even if LLM fails."
        }
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value=None):  # LLM returns None on failure
            response = client.post("/articles/", json=article_data)
            
            assert response.status_code == 201
            data = response.json()
            assert data["summary"] is None  # Article saved without summary
            assert data["title"] == article_data["title"]
    
    def test_create_article_duplicate_url(self, client, sample_article_data):
        """Test 409 conflict when creating article with duplicate URL"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            # Create first article
            client.post("/articles/", json=sample_article_data)
            
            # Try to create duplicate
            response = client.post("/articles/", json=sample_article_data)
            
            assert response.status_code == 409
            assert "already exists" in response.json()["detail"]
    
    def test_create_article_invalid_url(self, client):
        """Test 422 validation error for invalid URL"""
        invalid_data = {
            "url": "not-a-valid-url",
            "title": "Test",
            "content": "Some content here."
        }
        
        response = client.post("/articles/", json=invalid_data)
        assert response.status_code == 422
    
    def test_create_article_content_too_short(self, client):
        """Test custom validator for content length"""
        invalid_data = {
            "url": "https://example.com/short",
            "title": "Short Content Test",
            "content": "Short"  # Less than 10 characters
        }
        
        response = client.post("/articles/", json=invalid_data)
        assert response.status_code == 422
        errors = response.json()
        assert "content" in str(errors).lower()
    
    def test_create_article_empty_title(self, client):
        """Test validation for empty title"""
        invalid_data = {
            "url": "https://example.com/empty-title",
            "title": "   ",  # Whitespace only
            "content": "Valid content here with enough characters."
        }
        
        response = client.post("/articles/", json=invalid_data)
        assert response.status_code == 422


class TestGetArticle:
    """Test GET /articles/{id} endpoint"""
    
    def test_get_article_success(self, client, sample_article_data):
        """Test retrieving existing article"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        response = client.get(f"/articles/{article_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == article_id
        assert data["title"] == sample_article_data["title"]
        assert data["url"] == sample_article_data["url"]
    
    def test_get_article_not_found(self, client):
        """Test 404 for non-existent article"""
        response = client.get("/articles/99999")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_get_article_invalid_id(self, client):
        """Test 422 for invalid article ID type"""
        response = client.get("/articles/not-a-number")
        
        assert response.status_code == 422


class TestUpdateArticle:
    """Test PUT /articles/{id} endpoint"""
    
    def test_update_article_title_only(self, client, sample_article_data):
        """Test updating only the title"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Original summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        update_data = {"title": "Updated Title"}
        response = client.put(f"/articles/{article_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["summary"] == "Original summary"  # Summary unchanged
    
    def test_update_article_content_regenerates_summary(self, client, sample_article_data):
        """Test that updating content triggers summary regeneration"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Original summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        update_data = {"content": "This is completely new content for the article."}
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="New AI summary"):
            response = client.put(f"/articles/{article_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == update_data["content"]
        assert data["summary"] == "New AI summary"  # Summary regenerated
    
    def test_update_article_both_fields(self, client, sample_article_data):
        """Test updating both title and content"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Original summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        update_data = {
            "title": "Completely Updated Title",
            "content": "Completely updated content with enough characters."
        }
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Updated summary"):
            response = client.put(f"/articles/{article_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == update_data["title"]
        assert data["content"] == update_data["content"]
        assert data["summary"] == "Updated summary"
    
    def test_update_article_not_found(self, client):
        """Test 404 when updating non-existent article"""
        update_data = {"title": "New Title"}
        response = client.put("/articles/99999", json=update_data)
        
        assert response.status_code == 404
    
    def test_update_article_invalid_data(self, client, sample_article_data):
        """Test validation on update"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        invalid_update = {"content": "Short"}  # Too short
        response = client.put(f"/articles/{article_id}", json=invalid_update)
        
        assert response.status_code == 422


class TestDeleteArticle:
    """Test DELETE /articles/{id} endpoint"""
    
    def test_delete_article_success(self, client, sample_article_data):
        """Test successful article deletion"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        # Delete article
        response = client.delete(f"/articles/{article_id}")
        assert response.status_code == 204
        assert response.content == b''  # No content in response
        
        # Verify article is gone
        get_response = client.get(f"/articles/{article_id}")
        assert get_response.status_code == 404
    
    def test_delete_article_not_found(self, client):
        """Test 404 when deleting non-existent article"""
        response = client.delete("/articles/99999")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_delete_article_idempotency(self, client, sample_article_data):
        """Test that deleting same article twice returns 404 second time"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Test summary"):
            create_response = client.post("/articles/", json=sample_article_data)
            article_id = create_response.json()["id"]
        
        # First deletion succeeds
        response1 = client.delete(f"/articles/{article_id}")
        assert response1.status_code == 204
        
        # Second deletion returns 404
        response2 = client.delete(f"/articles/{article_id}")
        assert response2.status_code == 404


class TestEndToEndWorkflow:
    """End-to-end workflow tests"""
    
    def test_complete_crud_workflow(self, client):
        """Test complete CRUD cycle: Create -> Read -> Update -> Delete"""
        # 1. CREATE
        create_data = {
            "url": "https://example.com/workflow-test",
            "title": "Workflow Test Article",
            "content": "This is content for testing the complete workflow."
        }
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Initial summary"):
            create_response = client.post("/articles/", json=create_data)
            assert create_response.status_code == 201
            article_id = create_response.json()["id"]
        
        # 2. READ
        read_response = client.get(f"/articles/{article_id}")
        assert read_response.status_code == 200
        assert read_response.json()["title"] == create_data["title"]
        
        # 3. UPDATE
        update_data = {"title": "Updated Workflow Title"}
        update_response = client.put(f"/articles/{article_id}", json=update_data)
        assert update_response.status_code == 200
        assert update_response.json()["title"] == "Updated Workflow Title"
        
        # 4. DELETE
        delete_response = client.delete(f"/articles/{article_id}")
        assert delete_response.status_code == 204
        
        # 5. VERIFY DELETION
        verify_response = client.get(f"/articles/{article_id}")
        assert verify_response.status_code == 404
    
    def test_multiple_articles(self, client, sample_article_data, sample_article_data_2):
        """Test creating and managing multiple articles"""
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Summary 1"):
            response1 = client.post("/articles/", json=sample_article_data)
            assert response1.status_code == 201
            id1 = response1.json()["id"]
        
        with patch('app.services.llm_service.llm_service.summarize_text', 
                   new_callable=AsyncMock, return_value="Summary 2"):
            response2 = client.post("/articles/", json=sample_article_data_2)
            assert response2.status_code == 201
            id2 = response2.json()["id"]
        
        # Both articles should be retrievable
        assert client.get(f"/articles/{id1}").status_code == 200
        assert client.get(f"/articles/{id2}").status_code == 200
        
        # Delete first, second should still exist
        client.delete(f"/articles/{id1}")
        assert client.get(f"/articles/{id1}").status_code == 404
        assert client.get(f"/articles/{id2}").status_code == 200
