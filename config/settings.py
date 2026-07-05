"""
Application-wide configuration and path resolution for Career Navigator.

All paths are derived from the project root — never hardcoded absolute strings.
The project root is determined by this file's location (config/ -> root).

Environment variables (all optional, sensible defaults provided):
    DB_PATH       - Relative path to SQLite DB from project root
    RESUME_DIR    - Relative path to resume storage directory
    GEMINI_MODEL  - Gemini model name
    ADZUNA_APP_ID - Adzuna API App ID (enables India job coverage)
    ADZUNA_API_KEY- Adzuna API key
    RAPIDAPI_KEY  - RapidAPI key for optional LinkedIn/Indeed providers
    RAPIDAPI_HOST - RapidAPI host, defaults to jsearch.p.rapidapi.com
    RAPIDAPI_SEARCH_PATH - RapidAPI endpoint path, defaults to /search
"""

import os
from pathlib import Path


def get_project_root() -> Path:
    """
    Returns the project root directory.

    Resolved relative to this file's location so it works regardless of
    the current working directory when the application starts.
    """
    # This file is at: <project_root>/config/settings.py
    return Path(__file__).resolve().parent.parent


def get_db_path() -> Path:
    """
    Returns the absolute path to the SQLite database file.

    Reads DB_PATH from the environment (relative to project root).
    Defaults to <project_root>/data/career_navigator.db.
    """
    relative = os.getenv("DB_PATH", "data/career_navigator.db")
    return get_project_root() / relative


def get_schema_path() -> Path:
    """
    Returns the absolute path to the SQL schema file.

    Always lives at <project_root>/database/schema.sql.
    """
    return get_project_root() / "database" / "schema.sql"


def get_resume_dir() -> Path:
    """
    Returns the absolute path to the directory for uploaded resumes.

    Reads RESUME_DIR from the environment (relative to project root).
    Defaults to <project_root>/data/resumes.
    """
    relative = os.getenv("RESUME_DIR", "data/resumes")
    return get_project_root() / relative


def get_gemini_model() -> str:
    """Returns the Gemini model name to use for all AI features."""
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def is_adzuna_configured() -> bool:
    """Returns True if Adzuna API credentials are available in the environment."""
    return bool(os.getenv("ADZUNA_APP_ID") and os.getenv("ADZUNA_API_KEY"))


def is_jooble_configured() -> bool:
    """Returns True if Jooble API key is available (aggregates Naukri, Indeed, etc.)."""
    return bool(os.getenv("JOOBLE_API_KEY"))


def is_jsearch_configured() -> bool:
    """Returns True if RapidAPI key is available for LinkedIn/Indeed via JSearch."""
    return bool(os.getenv("RAPIDAPI_KEY"))
