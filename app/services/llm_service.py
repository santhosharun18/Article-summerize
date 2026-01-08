import httpx
from app.config import get_settings
from typing import Optional
import logging

settings = get_settings()
logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for interacting with Groq LLM API
    Handles article summarization with proper error handling
    """
    
    def __init__(self):
        self.api_key = settings.groq_api_key
        self.api_url = settings.groq_api_url
        self.timeout = 30.0  # 30 second timeout for LLM calls
        
    async def summarize_text(self, content: str) -> Optional[str]:
        """
        Summarize article content using Groq LLM API
        
        Args:
            content: Full article text to summarize
            
        Returns:
            Summary string or None if API fails (graceful degradation)
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Truncate content to fit within token limits (safety measure)
        truncated_content = content[:4000]
        
        payload = {
            "model": "llama-3.1-8b-instant",  # Fast Groq model
            "messages": [
                {
                    "role": "system",
                    "content": "You are a concise article summarizer. Provide a clear 3-sentence summary that captures the main points."
                },
                {
                    "role": "user",
                    "content": f"Summarize this article:\n\n{truncated_content}"
                }
            ],
            "temperature": 0.3,  # Lower temperature for consistent summaries
            "max_tokens": 200
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_url,
                    json=payload,
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                summary = data["choices"][0]["message"]["content"].strip()
                logger.info(f"Successfully generated summary ({len(summary)} chars)")
                return summary
                
        except httpx.TimeoutException:
            logger.error("LLM API timeout - request took longer than 30 seconds")
            return None
            
        except httpx.HTTPStatusError as e:
            logger.error(f"LLM API HTTP error: {e.response.status_code} - {e.response.text}")
            return None
            
        except KeyError as e:
            logger.error(f"Unexpected LLM API response format: {e}")
            return None
            
        except Exception as e:
            logger.error(f"Unexpected error calling LLM API: {str(e)}")
            return None


# Singleton instance
llm_service = LLMService()
