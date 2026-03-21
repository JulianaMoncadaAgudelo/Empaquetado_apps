# Task and User Story Management System

A production-oriented Flask web application for managing tasks and user stories, with optional AI-assisted generation via a local LLM (Ollama). The project demonstrates containerization (Docker and Docker Compose), automated testing, continuous integration with GitHub Actions, and optional deployment paths to Azure Container Registry and Azure Container Apps.

**Repository:** [https://github.com/JulianaMoncadaAgudelo/Proyecto-final-UNIR](https://github.com/JulianaMoncadaAgudelo/Proyecto-final-UNIR)

---

## Project Overview

This application provides authenticated access to a small task and agile user-story workflow. Users register and sign in; the first registered account receives administrator privileges. Administrators can manage users and see all tasks; standard users work with their assigned work items. The main value flow is: capture a short natural-language prompt, generate a structured user story through the AI integration, then generate and persist tasks linked to that story. Request payloads are validated with Pydantic, and persistence uses SQLAlchemy. The interface is server-rendered with Jinja2 and Bootstrap 5.

The codebase is organized into clear modules (`config`, `models`, `schemas`, `services`) to keep routing, data access, and external integrations maintainable.

---

## Main Features

- **Authentication and authorization** — Registration, login, logout, and session management with Flask-Login; passwords stored using Werkzeug hashing (not plaintext).
- **User stories** — List and create stories from prompts; optional LLM expansion into structured fields (project, role, goal, priority, estimates, and related metadata).
- **Task generation** — Generate tasks from a user story via the AI service and browse them per story.
- **Task CRUD** — Create, edit, delete, and update status (pending, in progress, in review, completed); optional risk and category fields.
- **JSON API** — REST-style endpoints for tasks for integration or future SPA clients.
- **AI-assisted task fields** — Endpoints to suggest description, category, effort, and risk notes using the same LLM client.
- **Database flexibility** — SQLite for local development by default; MySQL (local, Docker Compose, or cloud such as Azure) via `DATABASE_URL`.
- **Operations** — Dockerfile, Docker Compose stack (app + MySQL), health check route (`GET /health`) for monitoring and smoke tests.

---

## Tech Stack

| Layer | Technology |
|--------|------------|
| Runtime | Python 3.12 |
| Web framework | Flask 3 |
| ORM | SQLAlchemy (Flask-SQLAlchemy) |
| Validation | Pydantic v2 |
| Auth | Flask-Login, Werkzeug (password hashing) |
| Database drivers | SQLite; MySQL via PyMySQL; `cryptography` for MySQL 8 authentication |
| Templates / UI | Jinja2, Bootstrap 5, Font Awesome |
| AI (optional) | Ollama HTTP API |
| Configuration | `python-dotenv`, environment variables |
| Testing | `pytest`, in-memory SQLite for tests |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions (tests, image build, optional registry push and Azure deploy) |

---

## Security and Sensitive Data

Sensitive values must **never** be committed to Git.

| Practice | Details |
|----------|---------|
| Local secrets | Copy `.env.example` to `.env`. The `.env` file is listed in `.gitignore` and must not be pushed. |
| CI/CD secrets | Store Azure and registry credentials as **GitHub Actions secrets** (encrypted at rest by GitHub). See the **CI/CD** section. |
| Azure service principal | Output files such as `azure/sp-github-actions.json` are gitignored; rotate credentials if exposed. |
| Passwords | User passwords are hashed before storage; do not log raw passwords or connection strings. |
| Production | Use a strong random `SECRET_KEY`, TLS for public endpoints, and managed database firewall rules (e.g. Azure) as required by your environment. For central secret storage in Azure, consider Azure Key Vault and inject values as environment variables in Container Apps. |

The repository only contains **templates** (`.env.example`) with placeholder values. Replace every secret in your private `.env` or cloud configuration.

---

## Installation and Setup

### Prerequisites

- Python 3.10 or higher (3.12 recommended)
- Git
- Optional: Docker and Docker Compose for the full stack
- Optional: Ollama for AI features
- Optional: MySQL if not using Docker Compose for the database

### Clone and connect this project to GitHub

If you are starting from a local folder and the remote is empty or you want to point `origin` to the course repository:

```bash
git clone https://github.com/JulianaMoncadaAgudelo/Proyecto-final-UNIR.git
cd Proyecto-final-UNIR
```

Or, if you already have the code locally:

```bash
cd /path/to/project
git init
git remote add origin https://github.com/JulianaMoncadaAgudelo/Proyecto-final-UNIR.git
git branch -M main
git add .
git commit -m "Initial commit"
git push -u origin main
```

Use a personal access token or SSH as required by your GitHub account.

### Python environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### Environment variables

Create `.env` from the template (do not commit `.env`):

```bash
cp .env.example .env
```

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Flask session signing; use a long random string in any shared or production environment. |
| `DATABASE_URL` | Optional. Omit for SQLite (`tareas.db`). For MySQL: `mysql+pymysql://user:password@host:3306/dbname`. |
| `FLASK_DEBUG` | `false` recommended for container and cloud runs. |
| Docker Compose–specific variables | See `.env.example` for MySQL credentials and published ports when using Compose. |

### Optional: Ollama

Install Ollama, start the service, and pull a model (for example `gemma3:1b` or `llama3.2`). Adjust the model name in `app.py` if you use a different tag.

---

## How to Run the Project

### Local (virtual environment)

```bash
python app.py
```

Open `http://localhost:5000`. Tables are created on first run. Register the first user (becomes admin), then sign in.

Run tests:

```bash
pytest tests/ -v
```

Tests use an in-memory database and do not touch your development database.

### Docker (image only)

```bash
docker build -t tareas-flask-app .
docker run -p 5000:5000 tareas-flask-app
```

By default the container uses SQLite inside the filesystem of the container (ephemeral unless you mount a volume).

### Docker Compose (application + MySQL)

```bash
cp .env.example .env
docker compose up --build
```

Application: `http://localhost:5000`. MySQL is exposed on host port `3307` by default (configurable). Health check: `GET http://localhost:5000/health` should return JSON with `status` and `database` fields.

Stop and remove volumes:

```bash
docker compose down -v
```

---

## Usage Example

1. Open the application and **register** with name, email, and password, then **log in**.
2. Open **User stories** (Spanish UI label: *Historias de Usuario*).
3. Enter a short prompt, for example: *"As a customer, I want to reset my password via email so that I can regain access to my account."*
4. Use the action to **generate a user story with AI**. When the request completes, the new story appears with structured fields.
5. On that story, use **generate tasks** to create linked tasks and open the story’s task list.
6. Use the **dashboard** or **new task** flows to edit items manually, change status, or assign work by name.

---

## CI/CD (GitHub Actions)

Workflow file: `.github/workflows/docker-publish.yml`.

On each push to `main`, `master`, or `parte2` (and on manual dispatch), the pipeline:

1. Runs **pytest**.
2. **Builds** the Docker image and runs **pytest inside the container**.
3. Optionally pushes to **Docker Hub** if `DOCKER_PUSH_ENABLED` is set and hub credentials are configured as secrets.
4. Optionally signs in to **Azure**, pushes to **Azure Container Registry**, and updates **Azure Container Apps** when repository variables and secrets are configured (see comments in the workflow and `azure/README.md`).

Never store Azure client secrets or registry passwords in the repository; use **GitHub Actions secrets** and **variables** only.

---

## Project Structure (brief)

```
├── app.py                 # Application factory routes: auth, dashboard, tasks, API, AI
├── config.py              # Configuration; database URI from environment
├── models.py              # SQLAlchemy models
├── schemas.py             # Pydantic schemas
├── extensions.py          # Shared Flask extensions
├── services/ai_service.py # Ollama client and prompts
├── templates/             # Jinja2 views
├── static/                # CSS and JavaScript
├── tests/                 # Pytest suite
├── Dockerfile
├── docker-compose.yml
├── docker-entrypoint.sh
├── scripts/               # Helper scripts (e.g. wait for MySQL in Compose)
├── azure/                 # Azure CLI helper scripts and documentation
└── .github/workflows/     # CI/CD definitions
```

---

## Future Improvements

- Migrate remaining Pydantic v2 deprecations (for example `ConfigDict` instead of nested `Config` classes) and SQLAlchemy 2.0 session patterns consistently.
- Add CSRF protection, stricter Content Security Policy, and rate limiting for public deployments.
- Split settings into explicit `development` / `staging` / `production` configuration classes.
- Increase automated coverage for JSON API routes and mock the AI service in tests to avoid external dependencies in CI.
- Structured logging, metrics, and expanded health checks beyond database connectivity.
- Abstract the LLM client behind an interface to support OpenAI or Azure OpenAI without changing route handlers.

---

## License and coursework

Use and attribution should follow your institution’s rules for the UNIR final project. This README describes the technical setup only.
