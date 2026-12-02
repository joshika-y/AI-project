"""
ZIP file handling module.
Extracts uploaded ZIP files and reads source code from them.
Does NOT modify or edit any repository — read-only operations.
"""

import os
import zipfile
from pathlib import Path
from typing import List, Tuple

from backend.config import settings


def validate_zip(file_path: str, file_size: int) -> Tuple[bool, str]:
    """Check if ZIP file is valid and within size limit."""
    max_bytes = settings.MAX_ZIP_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        return False, f"ZIP file exceeds {settings.MAX_ZIP_SIZE_MB}MB limit"

    if not zipfile.is_zipfile(file_path):
        return False, "File is not a valid ZIP archive"

    return True, ""


def extract_zip(zip_path: str, extract_to: str) -> Tuple[int, List[str]]:
    """
    Extract ZIP file to a folder.
    Skips hidden folders and common non-source directories.
    Returns (file_count, list of extracted source file paths).
    """
    extract_dir = Path(extract_to).resolve()
    extract_dir.mkdir(parents=True, exist_ok=True)

    source_files = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            # Skip directories and macOS metadata
            if member.endswith("/") or member.startswith("__MACOSX"):
                continue

            parts = Path(member).parts
            if any(skip in parts for skip in settings.SKIP_FOLDERS):
                continue

            ext = Path(member).suffix.lower()
            if ext not in settings.SOURCE_EXTENSIONS:
                continue

            # Safe extraction — prevent path traversal
            target = (extract_dir / member).resolve()
            if not str(target).startswith(str(extract_dir)):
                continue

            target.parent.mkdir(parents=True, exist_ok=True)

            try:
                with zf.open(member) as src, open(target, "wb") as dst:
                    dst.write(src.read())
                source_files.append(member)
            except Exception:
                continue

    return len(source_files), source_files


def read_source_files(extract_dir: str) -> str:
    """
    Read all source files from an extracted project folder.
    Returns combined text with file headers for the LLM.
    """
    extract_path = Path(extract_dir)
    if not extract_path.exists():
        return ""

    combined_parts = []
    total_chars = 0
    max_chars = settings.MAX_CONTEXT_CHARS

    # Walk directory and read source files
    for root, dirs, files in os.walk(extract_path):
        # Skip ignored folders
        dirs[:] = [d for d in dirs if d not in settings.SKIP_FOLDERS]

        for filename in sorted(files):
            ext = Path(filename).suffix.lower()
            if ext not in settings.SOURCE_EXTENSIONS:
                continue

            file_path = Path(root) / filename
            try:
                content = _read_text_file(str(file_path))
            except Exception:
                continue

            if not content.strip():
                continue

            rel_path = file_path.relative_to(extract_path)
            header = f"\n\n--- FILE: {rel_path} ---\n"

            # Cap lines per file to keep prompts fast
            lines = content.split("\n")
            max_lines = settings.MAX_LINES_PER_FILE
            if len(lines) > max_lines:
                content = "\n".join(lines[:max_lines]) + f"\n... ({len(lines) - max_lines} more lines)"

            chunk = header + content

            # Stop if we exceed context limit
            if total_chars + len(chunk) > max_chars:
                remaining = max_chars - total_chars
                if remaining > 200:
                    combined_parts.append(chunk[:remaining] + "\n... (truncated)")
                break

            combined_parts.append(chunk)
            total_chars += len(chunk)

    return "".join(combined_parts)


def _read_text_file(file_path: str) -> str:
    """Read a text file with UTF-8, fallback to latin-1."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1") as f:
            return f.read()


def get_file_tree(extract_dir: str) -> str:
    """Build a visual directory tree of the extracted project."""
    extract_path = Path(extract_dir)
    if not extract_path.exists():
        return "(no files)"

    lines = []
    for root, dirs, files in os.walk(extract_path):
        dirs[:] = sorted(d for d in dirs if d not in settings.SKIP_FOLDERS)
        level = len(Path(root).relative_to(extract_path).parts)
        indent = "  " * level
        folder_name = Path(root).name if level > 0 else extract_path.name
        if level > 0:
            lines.append(f"{indent}📁 {folder_name}/")
        for f in sorted(files):
            ext = Path(f).suffix.lower()
            if ext in settings.SOURCE_EXTENSIONS:
                lines.append(f"{indent}  📄 {f}")

    return "\n".join(lines) if lines else "(empty)"


def get_project_stats(extract_dir: str) -> dict:
    """Collect statistics about the extracted project."""
    extract_path = Path(extract_dir)
    file_count = 0
    python_files = 0
    total_lines = 0
    file_names = []

    if not extract_path.exists():
        return {
            "file_count": 0, "python_files": 0,
            "total_lines": 0, "file_list": "",
        }

    for root, dirs, files in os.walk(extract_path):
        dirs[:] = [d for d in dirs if d not in settings.SKIP_FOLDERS]
        for filename in files:
            ext = Path(filename).suffix.lower()
            if ext not in settings.SOURCE_EXTENSIONS:
                continue
            file_path = Path(root) / filename
            file_count += 1
            rel = str(file_path.relative_to(extract_path))
            file_names.append(rel)
            if ext == ".py":
                python_files += 1
            try:
                content = _read_text_file(str(file_path))
                total_lines += content.count("\n") + 1
            except Exception:
                pass

    return {
        "file_count": file_count,
        "python_files": python_files,
        "total_lines": total_lines,
        "file_list": ", ".join(file_names),
    }


def save_doc_to_disk(project_id: int, project_name: str, content: str) -> str:
    """Save generated documentation as README.md in docs folder."""
    docs_dir = settings.DOCS_DIR / f"project_{project_id}"
    docs_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in project_name)
    file_path = docs_dir / f"{safe_name}_README.md"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return str(file_path)
