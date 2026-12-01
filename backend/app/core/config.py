from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    PROJECT_NAME: str = "BidForge AI API (Basic Auth)"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "bidforge-dev-secret-key-12345"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 11520  # 8 days
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/bidforge"
    
    # Vector DB
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    
    # OpenAI API
    OPENAI_API_KEY: str = ""

    # Mistral API (generation fallback when no OpenAI key is set)
    MISTRAL_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
