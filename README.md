# Task and User Story Management System

A Flask-based web application for managing tasks and user stories with optional AI-assisted generation. La aplicación responde con un mensaje de bienvenida en la raíz (`/`), está contenerizada con Docker y configurada con pipeline de integración continua (GitHub Actions). The system supports user authentication, role-based access, and integration with a local LLM (Ollama) to generate user stories from natural language prompts and to derive tasks from those stories. The backend is structured in multiple modules (config, models, schemas, services) and can use either SQLite or MySQL as the database.

---

## Project Overview

This project implements a full-stack task and user-story management tool. Users register and log in; administrators can manage users and all tasks, while regular users see tasks assigned to them. The core workflow is: write a short prompt describing a feature, generate a structured user story via AI, then generate a set of tasks for that story. Data is validated with Pydantic schemas and persisted with SQLAlchemy. The UI is built with Jinja2 templates and Bootstrap 5.

---

## Main Features

- **Authentication and authorization**: Registration, login, logout; session handling with Flask-Login. First registered user is an administrator.
- **User stories**: List all user stories; create new ones by submitting a text prompt. The app calls an LLM (Ollama) to produce a full user story (project, role, goal, reason, description, priority, story points, effort hours) and stores it in the database.
- **Task generation from user stories**: For each user story, trigger AI-generated tasks (title, description, priority, effort, category, status) and store them linked to the story. View tasks per story on a dedicated page.
- **Task management**: Create, edit, and delete tasks manually; change task status (pending, in progress, in review, completed). Optional fields include category, risk analysis, and mitigation.
- **REST API for tasks**: CRUD endpoints for tasks (JSON) for integration with other tools or front ends.
- **AI helpers for tasks**: Endpoints to generate task description, category, effort estimate, and risk audit using the same LLM service.
- **Database flexibility**: Configured for MySQL (local or cloud, e.g. Azure) or SQLite via environment variables. Schema and migrations support existing tables.

---

## Tech Stack

| Layer        | Technology                          |
|-------------|--------------------------------------|
| Backend     | Python 3, Flask 3                    |
| ORM         | SQLAlchemy (Flask-SQLAlchemy)        |
| Validation  | Pydantic v2                          |
| Auth        | Flask-Login, Werkzeug (password hashing) |
| Database    | SQLite (default) or MySQL (PyMySQL) |
| Frontend    | Jinja2, Bootstrap 5, Font Awesome   |
| AI          | Ollama (local LLM API)               |
| Config      | python-dotenv, env-based config     |
| Tests       | pytest, in-memory SQLite             |

---

## Installation and Setup

### Prerequisites

- Python 3.10 or higher
- (Optional) Ollama installed and running locally if you want AI features
- (Optional) MySQL server if you prefer MySQL over SQLite

### Steps

1. Clone or download the project and open a terminal in the project root.

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/macOS
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. (Optional) Configure environment variables. Create a `.env` file in the project root if you need to override defaults:

   - `DATABASE_URL` – Database connection string. If not set, the app uses SQLite and creates `tareas.db` in the project root.
     - SQLite (default): no variable needed.
     - MySQL: `DATABASE_URL=mysql+pymysql://user:password@host:3306/database_name`
   - `SECRET_KEY` – Secret for session signing. Set a strong value in production.

5. (Optional) If you use Ollama for AI, start Ollama and pull a model (e.g. `ollama pull gemma3:1b` or `llama3.2`). The app is configured to use a model name that you can change in `app.py` if needed.

---

## How to Run the Project

From the project root with the virtual environment activated:

```bash
python app.py
```

The server starts at `http://0.0.0.0:5000`. Open `http://localhost:5000` in a browser. On first run, the application creates the database tables if they do not exist. Register a user; the first user is an administrator. Then log in and use the dashboard, user stories, and task pages.

To run the test suite:

```bash
pytest tests/ -v
```

Tests use an in-memory SQLite database (see `config.TestingConfig`) and do not modify your main database.

---

## Usage Example

1. Go to `http://localhost:5000` and register with name, email, and password. Log in.
2. In the navigation, open **Historias de Usuario** (User Stories).
3. In the form, enter a short prompt, for example: *"As a customer, I want to reset my password via email so that I can regain access to my account."*
4. Click **Generar Historia de Usuario con IA**. After the request completes, a new user story appears in the list with project, role, goal, reason, description, priority, and estimates.
5. On that story card, click **Generar Tareas**. The app calls the LLM to generate several tasks (e.g. backend endpoint, email sending, UI) and saves them. You are redirected to the story’s task list.
6. From **Dashboard** or **Nueva Tarea** you can create or edit tasks manually, change status, and assign them to team members (by name).

---

## Docker

### Construir la imagen

```bash
docker build -t tareas-flask-app .
```

### Ejecutar el contenedor

```bash
docker run -p 5000:5000 tareas-flask-app
```

Abre `http://localhost:5000` en el navegador. La aplicación usa SQLite por defecto; los datos se guardan dentro del contenedor.

---

## Integración continua (GitHub Actions)

El proyecto incluye un pipeline de CI en `.github/workflows/docker-publish.yml` que:

1. **Descarga el código** desde el repositorio.
2. **Ejecuta pruebas** con pytest (en el entorno CI y dentro del contenedor).
3. **Construye la imagen Docker** a partir del Dockerfile para verificar que el contenedor se genera correctamente.
4. **Subida a Docker Hub** (opcional): preparado para cuando tengas credenciales; por defecto no se ejecuta.

El pipeline funciona sin configuración adicional. Se ejecuta en cada push a las ramas `main`, `master` o `parte2`. También puedes lanzarlo manualmente desde **Actions** → **Docker Build and Test** → **Run workflow**.

### Activar la subida a Docker Hub (opcional)

Cuando tengas cuenta y token de Docker Hub:

1. **Settings** → **Secrets and variables** → **Actions**
2. **Variables**: crea `DOCKER_PUSH_ENABLED` = `true`
3. **Secrets**: añade `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN`

Con esto, el pipeline comenzará a subir la imagen a Docker Hub en cada ejecución.

---

## Project Structure

```
project_root/
├── app.py              # Flask app, routes (auth, dashboard, tasks, user-stories, API, AI)
├── config.py           # Config and TestingConfig; database URI from env
├── Dockerfile          # Imagen Docker para la aplicación
├── .dockerignore       # Archivos excluidos del build
├── extensions.py       # Flask-SQLAlchemy and Flask-Login instances
├── models.py           # SQLAlchemy models: Usuario, UserStory, Task
├── schemas.py          # Pydantic schemas: UserStorySchema, TaskSchema, list wrappers
├── migrate_db.py      # Optional script to add columns/tables to an existing DB
├── requirements.txt
├── .github/
│   └── workflows/
│       └── docker-publish.yml   # Pipeline CI: tests y build de imagen Docker
├── services/
│   ├── __init__.py
│   └── ai_service.py   # Ollama client; prompts for user stories, tasks, descriptions, etc.
├── templates/          # Jinja2 HTML (index/bienvenida, base, login, register, dashboard, user-stories, tasks, …)
├── static/
│   ├── css/
│   └── js/
└── tests/
    ├── conftest.py     # Pytest fixtures: app, client, usuario (test DB)
    ├── test_schemas.py # Pydantic validation tests
    └── test_app.py     # Flask route tests (auth, user-stories, tasks)
```

---

## Future Improvements

- Replace deprecated patterns (e.g. Pydantic `Config` class with `ConfigDict`; SQLAlchemy `Query.get` with `Session.get`) to align with current library versions.
- Add rate limiting and CSRF protection for production.
- Use environment-specific config (development, staging, production) and secure `SECRET_KEY` and database credentials.
- Extend test coverage to API endpoints and AI service mocking.
- Add logging, health-check endpoint, and Docker Compose para entornos multicontenedor.
- Support additional LLM providers (e.g. OpenAI, Azure) behind a common interface.
