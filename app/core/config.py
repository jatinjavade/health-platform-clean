import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Employee Health Intelligence Platform"
    API_V1_STR: str = "/api/v1"
    
    # Database Configuration: Defaults to SQLite for zero-config local run,
    # or set DATABASE_URL=postgresql://user:pass@localhost:5432/health_db for production
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./health_platform.db")
    
    # Gemini AI Vision Configuration (Free Tier by default)
    # Get your free key at: https://aistudio.google.com/
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    
    # Rate limit pacing for Google Gemini Free Tier:
    # Free tier limit is 15 requests per minute (RPM).
    # When upgrading to paid tier in future, increase to 1000 in .env!
    GEMINI_RPM_LIMIT: int = int(os.getenv("GEMINI_RPM_LIMIT", "15"))
    
    # Batch Processing Concurrency
    MAX_CONCURRENT_WORKERS: int = int(os.getenv("MAX_CONCURRENT_WORKERS", "16"))
    
    # Storage Directory
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", "./storage")
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "*")

    # CORS Allowed Origins (comma-separated in .env, e.g. "https://app.example.com,https://admin.example.com")
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "*")

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
