# AI Documentation Assistant

A student mini project that generates technical documentation from a Python project ZIP using **local Ollama** and **Mistral**.

Upload a ZIP → AI reads your code → download Markdown documentation.  
**Does not edit your repository.** Everything runs on your machine.

---

## Features

- Upload project as a `.zip` file (no GitHub cloning)
- Single fast AI pass with Mistral (~1–4 minutes)
- Generates: overview, architecture, file reference, API docs, installation, usage, README
- View, copy, or download documentation
- Project history stored in SQLite

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Frontend | HTML, CSS, Bootstrap 5, Vanilla JavaScript |
| Database | SQLite |
| AI | Ollama + Mistral (local) |

---

## Project Structure

```
AI Documentation Generator/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Settings (reads .env)
│   ├── database/
│   │   ├── db.py            # SQLite connection
│   │   └── models.py        # Project model
│   ├── routes/
│   │   └── projects.py      # Upload, generate, history APIs
│   ├── schemas/
│   │   └── schemas.py       # Request/response models
│   └── services/
│       ├── ollama_service.py    # Ollama API client
│       ├── zip_handler.py       # ZIP extract & file reading
│       └── doc_generator.py     # Documentation generation
├── frontend/
│   ├── index.html           # Home
│   ├── upload.html          # Upload ZIP
│   ├── documentation.html   # View docs
│   ├── history.html         # Past projects
│   ├── css/style.css
│   └── js/                  # api.js, upload.js, etc.
├── database/                # app.db (auto-created)
├── uploads/                 # Extracted ZIPs (auto-created)
├── docs/                    # Saved README files (auto-created)
├── .env                     # Configuration (mistral)
├── .env.example             # Config template
├── requirements.txt
├── run.bat                  # Windows quick start
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- **Ollama** — [ollama.com/download](https://ollama.com/download)

---

## Setup

### 1. Install Ollama and pull Mistral

```bash
ollama pull mistral
```

Ollama usually runs automatically after install. If the app shows **Ollama Offline**, run:

```bash
ollama serve
```

### 2. Create virtual environment and install dependencies

```bash
cd "AI Documentation Generator"
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Environment configuration

The project includes a `.env` file with Mistral as the default model:

```env
OLLAMA_MODEL=mistral
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_NUM_PREDICT=2500
OLLAMA_TIMEOUT_SECONDS=300
```

Copy `.env.example` to `.env` if needed. Restart the server after any changes.

### 4. Run the application

**Windows (recommended):**

```bash
.\venv\Scripts\Activate.ps1
.\venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000
```

Or double-click **`run.bat`**.

Open: **http://localhost:8000**

API docs: **http://localhost:8000/docs**

---

## How to Use

1. Zip your Python project folder locally
2. Open **Upload** → enter project name → upload `.zip`
3. Click **Generate Documentation** (wait 1–4 minutes)
4. View results on **Documentation** page or **Download** as `.md`
5. Past projects appear in **History**

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `mistral` | Model name |
| `OLLAMA_NUM_PREDICT` | `2500` | Max tokens to generate |
| `OLLAMA_TIMEOUT_SECONDS` | `300` | Request timeout (seconds) |
| `MAX_CONTEXT_CHARS` | `12000` | Max source code sent to AI |
| `MAX_LINES_PER_FILE` | `80` | Lines read per file |
| `MAX_ZIP_SIZE_MB` | `20` | Max upload size |
| `DEBUG` | `true` | SQLAlchemy query logging |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/ollama/status` | Ollama + model status |
| `POST` | `/api/upload` | Upload ZIP (`name` + `zip_file`) |
| `POST` | `/api/projects/{id}/generate` | Generate documentation |
| `GET` | `/api/projects` | List all projects |
| `GET` | `/api/projects/{id}` | Get project + docs |
| `GET` | `/api/projects/{id}/download` | Download as `.md` |
| `DELETE` | `/api/projects/{id}` | Delete project |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: pydantic_settings` | Activate venv: `.\venv\Scripts\Activate.ps1` |
| Ollama Offline | Start Ollama app or run `ollama serve` |
| Model not found | Run `ollama pull mistral` |
| Port 8000 in use | Stop old server or use `--port 8001` |
| Generation timeout | Use a smaller ZIP or increase `OLLAMA_TIMEOUT_SECONDS` |
| No source files in ZIP | Include `.py`, `.md`, or `.txt` files |
| Raw code in docs | Regenerate with latest version (single-pass, cleaned output) |

---

## Switching AI Model

| Model | Command | Notes |
|-------|---------|-------|
| **mistral** (default) | `ollama pull mistral` | Faster, recommended |
| llama3.2 | `ollama pull llama3.2` | Slower, higher quality |

Set `OLLAMA_MODEL` in `.env` and restart the server.

---

## Data Folders

These folders are created automatically at runtime:

| Folder | Purpose |
|--------|---------|
| `database/` | SQLite database (`app.db`) |
| `uploads/` | Extracted project files |
| `docs/` | Downloaded README backups |

You can safely delete contents of `uploads/project_*` and `docs/project_*` to free space. The app recreates them on next upload.

---

## License

Student educational project — free to use and modify for learning.
