"""
FastAPI application entry point.
Agentic AI Documentation Generation and Maintenance Assistant

Run with:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Then open: http://localhost:8000
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import ensure_directories, settings
from backend.database.db import init_db
from backend.routes import projects
from backend.schemas.schemas import HealthResponse

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create folders and database tables."""
    ensure_directories()
    init_db()
    print(f"[OK] {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"[OK] Ollama: {settings.OLLAMA_BASE_URL} | Model: {settings.OLLAMA_MODEL}")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Upload a Python project ZIP and generate documentation with local Ollama AI",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


# ---------- Frontend Pages ----------

@app.get("/")
def home_page():
    """Home page."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/upload")
def upload_page():
    """Upload project page."""
    return FileResponse(str(FRONTEND_DIR / "upload.html"))


@app.get("/documentation")
def documentation_page():
    """View generated documentation."""
    return FileResponse(str(FRONTEND_DIR / "documentation.html"))


@app.get("/history")
def history_page():
    """Project history page."""
    return FileResponse(str(FRONTEND_DIR / "history.html"))
