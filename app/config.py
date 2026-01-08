from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application configuration using Pydantic Settings"""
    database_url: str
    groq_api_key: str
    groq_api_url: str = "https://api.groq.com/openai/v1/chat/completions"
    environment: str = "development"
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    """Cache settings to avoid reading .env multiple times"""
    return Settings()
