import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Ensure environment variables are loaded with override=True
load_dotenv(BASE_DIR / ".env", override=True)


class Config:
    """Base application configuration."""
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-key-change-before-deployment"
    )

    _raw_db_url = os.getenv("DATABASE_URL", "").strip()
    SQLALCHEMY_DATABASE_URI = (
        _raw_db_url if _raw_db_url else f"sqlite:///{BASE_DIR / 'instance' / 'code_review.db'}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.getenv("COOKIE_SECURE", "false").lower() == "true"
    )

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

    @classmethod
    def get_gemini_key(cls) -> str:
        return os.getenv("GEMINI_API_KEY", "").strip()

    @classmethod
    def get_gemini_model(cls) -> str:
        return os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
