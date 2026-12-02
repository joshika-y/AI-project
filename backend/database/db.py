"""
Database connection and session management.
Uses SQLite with SQLAlchemy.
"""

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from backend.config import ensure_directories, settings
from backend.database.models import Base

# Columns required by the current Project model
_REQUIRED_PROJECT_COLUMNS = {
    "name", "upload_date", "file_count", "file_list",
    "status", "generated_documentation",
}

# Ensure database folder exists before connecting
ensure_directories()

# SQLite engine - check_same_thread=False is required for FastAPI
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=settings.DEBUG,
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Create tables, or reset if an old database schema is detected."""
    inspector = inspect(engine)
    if inspector.has_table("projects"):
        existing = {c["name"] for c in inspector.get_columns("projects")}
        if not _REQUIRED_PROJECT_COLUMNS.issubset(existing):
            # Old schema from v1 — drop all tables and recreate
            print("[DB] Old schema detected — recreating database tables...")
            Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    Dependency that provides a database session per request.
    Closes the session when the request is finished.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
