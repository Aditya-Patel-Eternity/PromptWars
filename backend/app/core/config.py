"""Application settings and safety guardrails loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

# Load .env from project root during local development (no-op in Cloud Run if unset).
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)


class Settings(BaseModel):
    """Central configuration for Notice2Action India."""

    app_name: str = "Notice2Action India"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Guardrails to control token usage, memory, and Cloud Run costs.
    max_file_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_text_length: int = 15_000
    allowed_mime_types: tuple[str, ...] = (
        "image/jpeg",
        "image/png",
        "image/webp",
        "application/pdf",
    )

    # Simple in-memory per-IP rate limiting for /api/analyze.
    rate_limit_requests: int = 10
    rate_limit_window_seconds: int = 600

    # Local dev frontend origin for Vite proxy / CORS.
    frontend_dev_origin: str = "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance reading GEMINI_API_KEY from environment."""
    raw_key = os.environ.get("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    return Settings(
        gemini_api_key=raw_key,
        gemini_model=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        or "gemini-3.5-flash-lite",
    )
