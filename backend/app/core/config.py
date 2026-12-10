"""
Application configuration loaded from environment variables.

Pydantic-Settings reads every field from the .env file automatically.
No value is ever hardcoded here — the .env.example file lists all keys.

The .env file lives at the project root (C:/Projects/ekis/.env).
We resolve its path relative to this file so the config works regardless
of which directory uvicorn is launched from.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List

# Navigate up from app/core/config.py → app/core → app → backend → project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"

# Suppress HuggingFace symlink warning on Windows (cosmetic only — caching still works)
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


class Settings(BaseSettings):
    # --- Application ---
    APP_NAME: str = "Enterprise Knowledge Intelligence System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str

    # --- Database ---
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "ekis_db"
    DB_USER: str
    DB_PASSWORD: str

    # Assembled from individual parts so the password never appears in a URL literal
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    # --- Gemini API ---
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # --- File Storage ---
    UPLOAD_DIR: str = "C:/Projects/ekis/data/uploads"
    PROCESSED_DIR: str = "C:/Projects/ekis/data/processed"
    VECTOR_STORE_DIR: str = "C:/Projects/ekis/data/vector_store"
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt"

    @property
    def ALLOWED_EXTENSIONS_LIST(self) -> List[str]:
        return [ext.strip() for ext in self.ALLOWED_EXTENSIONS.split(",")]

    # --- Embeddings ---
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # --- Vector Store ---
    VECTOR_STORE_TYPE: str = "chromadb"

    # --- Auth ---
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- CORS ---
    FRONTEND_URL: str = "http://localhost:8501"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = True


# Single shared instance imported everywhere in the application
settings = Settings()
