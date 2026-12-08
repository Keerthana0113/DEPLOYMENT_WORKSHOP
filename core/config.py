"""Application configuration loaded from environment variables.

Copy `.env.example` to `.env` and set `GEMINI_API_KEY` from
https://aistudio.google.com/ before running modules that call Gemini.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load `.env` from the project root so scripts work no matter which cwd you use.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


class ConfigError(RuntimeError):
    """Raised when a required environment variable is missing or invalid."""


def get_gemini_api_key() -> str:
    """Validate and return the Gemini API key.

    Returns:
        A non-empty Gemini API key string from the environment.

    Raises:
        ConfigError: If the key is missing or still set to the placeholder value.

    Example:
        >>> # With a real key in `.env`:
        >>> # key = get_gemini_api_key()  # doctest: +SKIP
        >>> # isinstance(key, str)
        True
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    placeholder = "your_google_ai_studio_api_key_here"
    if not api_key or api_key == placeholder:
        raise ConfigError(
            "Missing GEMINI_API_KEY.\n"
            "1) Copy `.env.example` to `.env`\n"
            "2) Create a free key at https://aistudio.google.com/\n"
            "3) Paste it into `.env` as GEMINI_API_KEY=...\n"
            "Then re-run this script."
        )
    return api_key


# Public settings shared by all modules.
# Prefer get_gemini_api_key() at call sites so missing keys fail with a clear message.
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
FIREBASE_CREDENTIALS_PATH: str = os.getenv(
    "FIREBASE_CREDENTIALS_PATH", "firebase-credentials.json"
).strip()
ALERT_WEBHOOK_URL: str = os.getenv("ALERT_WEBHOOK_URL", "").strip()
PROJECT_ROOT: Path = _PROJECT_ROOT
CACHE_PATH: Path = _PROJECT_ROOT / "cache.json"
LOCAL_TICKETS_PATH: Path = _PROJECT_ROOT / "local_tickets.json"
