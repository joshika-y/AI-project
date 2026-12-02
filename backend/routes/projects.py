"""
API routes for the Documentation Assistant.
Handles ZIP upload, documentation generation, history, and download.
"""

import os
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.db import get_db
from backend.database.models import Project
from backend.schemas.schemas import (
    GenerateResponse,
    MessageResponse,
    ProjectDetail,
    ProjectSummary,
    ProjectUploadResponse,
)
from backend.services.doc_generator import generate_documentation
from backend.services.ollama_service import ollama_service
from backend.services.zip_handler import extract_zip, validate_zip

router = APIRouter(prefix="/api", tags=["Projects"])


# ---------- Ollama Status ----------

@router.get("/ollama/status")
async def ollama_status():
    """Check if Ollama is running."""
    return await ollama_service.check_connection()


# ---------- Upload ZIP ----------

@router.post("/upload", response_model=ProjectUploadResponse)
async def upload_project(
    name: str = Form(...),
    zip_file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Module 1 & 2: Upload a ZIP file and extract source files.
    Does NOT clone GitHub — user must upload ZIP manually.
    """
    if not name.strip():
        raise HTTPException(status_code=400, detail="Project name is required")

    if not zip_file.filename or not zip_file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a .zip file")

    # Save ZIP temporarily
    project = Project(name=name.strip(), status="uploaded")
    db.add(project)
    db.commit()
    db.refresh(project)

    project_dir = settings.UPLOADS_DIR / f"project_{project.id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    zip_path = project_dir / "upload.zip"

    try:
        content = await zip_file.read()
        with open(zip_path, "wb") as f:
            f.write(content)

        # Validate ZIP
        valid, error_msg = validate_zip(str(zip_path), len(content))
        if not valid:
            db.delete(project)
            db.commit()
            raise HTTPException(status_code=400, detail=error_msg)

        # Extract files
        extract_dir = project_dir / "source"
        file_count, file_list = extract_zip(str(zip_path), str(extract_dir))

        if file_count == 0:
            shutil.rmtree(project_dir, ignore_errors=True)
            db.delete(project)
            db.commit()
            raise HTTPException(
                status_code=400,
                detail="No source files found in ZIP. Include .py, .md, or .txt files.",
            )

        # Update project record
        project.file_count = file_count
        project.file_list = ", ".join(file_list[:20])  # Store first 20 for display
        if len(file_list) > 20:
            project.file_list += f" ... and {len(file_list) - 20} more"
        db.commit()
        db.refresh(project)

        return ProjectUploadResponse(
            id=project.id,
            name=project.name,
            upload_date=project.upload_date,
            file_count=project.file_count,
            file_list=project.file_list,
            status=project.status,
            message=f"ZIP uploaded and {file_count} source files extracted successfully.",
        )

    except HTTPException:
        raise
    except Exception as e:
        shutil.rmtree(project_dir, ignore_errors=True)
        db.delete(project)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


# ---------- Generate Documentation ----------

@router.post("/projects/{project_id}/generate", response_model=GenerateResponse)
async def generate_docs(project_id: int, db: Session = Depends(get_db)):
    """
    Module 3 & 4: Read source code and generate AI documentation.
  """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Check Ollama
    ollama_check = await ollama_service.check_connection()
    if not ollama_check["connected"]:
        raise HTTPException(status_code=503, detail=ollama_check["message"])

    extract_dir = settings.UPLOADS_DIR / f"project_{project_id}" / "source"
    if not extract_dir.exists():
        raise HTTPException(status_code=400, detail="Source files not found. Re-upload the ZIP.")

    try:
        documentation = await generate_documentation(
            project_id=project.id,
            project_name=project.name,
            extract_dir=str(extract_dir),
            file_list=project.file_list or "",
        )

        project.generated_documentation = documentation
        project.status = "completed"
        db.commit()
        db.refresh(project)

        word_count = len(documentation.split())

        return GenerateResponse(
            id=project.id,
            name=project.name,
            status=project.status,
            message=f"Documentation generated! ({word_count:,} words)",
            generated_documentation=documentation,
            word_count=word_count,
            section_count=7,
        )

    except ValueError as e:
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))
    except TimeoutError as e:
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=504, detail=str(e))
    except Exception as e:
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


# ---------- History ----------

@router.get("/projects", response_model=list[ProjectSummary])
def list_projects(db: Session = Depends(get_db)):
    """Get all uploaded projects (history page)."""
    projects = db.query(Project).order_by(Project.upload_date.desc()).all()

    return [
        ProjectSummary(
            id=p.id,
            name=p.name,
            upload_date=p.upload_date,
            file_count=p.file_count,
            status=p.status,
            has_documentation=bool(p.generated_documentation),
        )
        for p in projects
    ]


@router.get("/projects/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Get project details with full generated documentation."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ---------- Download ----------

@router.get("/projects/{project_id}/download")
def download_documentation(project_id: int, db: Session = Depends(get_db)):
    """
    Module 5: Download generated documentation as README.md.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if not project.generated_documentation:
        raise HTTPException(status_code=400, detail="No documentation generated yet.")

    safe_name = "".join(
        c if c.isalnum() or c in ("-", "_") else "_" for c in project.name
    )
    filename = f"{safe_name}_README.md"

    return PlainTextResponse(
        content=project.generated_documentation,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------- Delete ----------

@router.delete("/projects/{project_id}", response_model=MessageResponse)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    """Delete a project and its files."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Remove uploaded files from disk
    project_dir = settings.UPLOADS_DIR / f"project_{project_id}"
    if project_dir.exists():
        shutil.rmtree(project_dir, ignore_errors=True)

    docs_dir = settings.DOCS_DIR / f"project_{project_id}"
    if docs_dir.exists():
        shutil.rmtree(docs_dir, ignore_errors=True)

    db.delete(project)
    db.commit()

    return MessageResponse(message=f"Project '{project.name}' deleted.")
