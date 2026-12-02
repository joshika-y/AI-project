"""
Application configuration.
All settings are loaded from environment variables with sensible defaults.
"""

from pathlib import Path

from pydantic_settings import BaseSettings

# Project root directory (parent of backend/)
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Central configuration for the application."""

    # Application
    APP_NAME: str = "AI Documentation Assistant"
    APP_VERSION: str = "2.2.0"
    DEBUG: bool = True

    # Paths
    DATABASE_DIR: Path = BASE_DIR / "database"
    UPLOADS_DIR: Path = BASE_DIR / "uploads"
    DOCS_DIR: Path = BASE_DIR / "docs"

    # SQLite database file (use forward slashes for SQLAlchemy URL on Windows)
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'database' / 'app.db').as_posix()}"

    # Ollama settings (local AI only)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"  # Default: mistral (faster). Alternative: "llama3.2"
    OLLAMA_NUM_PREDICT: int = 2500   # Max tokens to generate (lower = faster)
    OLLAMA_TIMEOUT_SECONDS: int = 300  # 5 minute timeout per request

    # ZIP upload limits
    MAX_ZIP_SIZE_MB: int = 20
    MAX_CONTEXT_CHARS: int = 12000   # Keep prompts small for speed
    MAX_LINES_PER_FILE: int = 80     # Cap lines read per source file

    # Source file extensions to read from extracted ZIP
    SOURCE_EXTENSIONS: set = {
        ".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml",
        ".cfg", ".ini", ".html", ".css", ".js",
    }

    # Folders to skip when extracting/reading
    SKIP_FOLDERS: set = {
        "__pycache__", ".git", ".venv", "venv", "node_modules",
        ".idea", ".vscode", "dist", "build", ".pytest_cache",
    }

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()


def ensure_directories() -> None:
    """Create required folders if they do not exist."""
    settings.DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    settings.DOCS_DIR.mkdir(parents=True, exist_ok=True)
