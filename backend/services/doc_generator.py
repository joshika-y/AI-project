"""
AI Documentation Generator — single-pass for speed.
One Ollama call reads source files and writes all documentation sections.
Typical time: 1-4 minutes on local hardware.
"""

import re
from datetime import datetime

from backend.config import settings
from backend.services.ollama_service import ollama_service
from backend.services.zip_handler import (
    get_file_tree,
    get_project_stats,
    read_source_files,
    save_doc_to_disk,
)


SYSTEM_PROMPT = """You are a Technical Documentation Writer.
Write clear Markdown documentation in ENGLISH PROSE.
Rules:
- Explain what the code does — NEVER paste entire source files
- Use short code snippets only (max 8 lines) for usage examples
- Use tables and bullet lists for structure
- Only document what exists in the code"""


DOCUMENTATION_PROMPT = """Generate complete project documentation for: **{project_name}**

**File structure:**
{file_tree}

**Stats:** {file_count} files, ~{total_lines} lines

Write ALL sections below in one Markdown document:

## 1. Project Overview
- 2 paragraph summary of what the project does
- Bullet list of key features (5-7 items)
- Technology stack table

## 2. Architecture
- How components connect (2-3 paragraphs)
- Simple Mermaid diagram (max 12 lines in ```mermaid block)
- Data flow steps (numbered list)

## 3. File Reference
- Table: File | Purpose | Main classes/functions
- One paragraph per file explaining its role (no code dumps)

## 4. API Documentation
- Document endpoints OR public functions in a table
- If none, say "No HTTP API — library/module project"

## 5. Installation
- Prerequisites table
- Numbered install steps with commands
- Troubleshooting table (3 rows)

## 6. Usage Guide
- Quick start (3 steps)
- 2 short usage examples (max 6 lines each)

## 7. README Summary
- GitHub-ready README (title, description, features, install, usage)

---
Analyze this source code (do NOT copy it into output):
{source_code}
"""


def _clean_ai_output(text: str) -> str:
    """Remove accidental source code dumps."""
    if not text:
        return ""
    text = re.sub(r"={60}\nFILE:.*?={60}\n", "", text, flags=re.DOTALL)
    text = re.sub(r"\n*SOURCE CODE:?\s*\n[\s\S]*$", "", text, flags=re.IGNORECASE)

    def trim_large_blocks(match):
        code = match.group(2)
        if len(code.strip().split("\n")) > 20:
            return "\n*[large code block omitted]*\n"
        return match.group(0)

    text = re.sub(r"```(\w*)\n([\s\S]*?)```", trim_large_blocks, text)
    return text.strip()


async def generate_documentation(
    project_id: int,
    project_name: str,
    extract_dir: str,
    file_list: str = "",
) -> str:
    """
    Single Ollama call — fast and simple.
    Reads source once, generates all sections at once.
    """
    print(f"[DOC] Reading source files for '{project_name}'...")
    source_code = read_source_files(extract_dir)

    if not source_code.strip():
        raise ValueError("No readable source files found. Include .py or .md files.")

    file_tree = get_file_tree(extract_dir)
    stats = get_project_stats(extract_dir)

    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    header = f"""# {project_name} — Technical Documentation

> Generated: {now} | Files: {stats['file_count']} | Lines: ~{stats['total_lines']}

---

"""

    prompt = DOCUMENTATION_PROMPT.format(
        project_name=project_name,
        file_tree=file_tree,
        file_count=stats["file_count"],
        total_lines=stats["total_lines"],
        source_code=source_code,
    )

    print(f"[DOC] Calling Ollama ({settings.OLLAMA_MODEL}) — single pass, please wait 1-4 min...")
    generated = await ollama_service.generate(
        prompt,
        system=SYSTEM_PROMPT,
        num_predict=settings.OLLAMA_NUM_PREDICT,
    )

    generated = _clean_ai_output(generated)
    if not generated.strip():
        raise ValueError("AI returned empty output. Check Ollama is running.")

    full_document = header + generated
    save_doc_to_disk(project_id, project_name, full_document)
    word_count = len(full_document.split())
    print(f"[DOC] Done! {word_count:,} words generated.")

    return full_document
