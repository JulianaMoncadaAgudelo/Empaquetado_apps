"""
Pruebas de validación de endpoints y flujo de la aplicación Flask.
Usa fixtures app, client y usuario definidos en conftest.py.
"""
import pytest


def test_health_returns_ok_and_database_connected(client):
    """GET /health devuelve 200 y confirma conexión a la BD de pruebas."""
    r = client.get("/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data.get("status") == "ok"
    assert data.get("database") == "connected"


def test_index_returns_welcome_when_not_authenticated(client):
    """GET / devuelve 200 con mensaje de saludo cuando no hay sesión."""
    r = client.get("/")
    assert r.status_code == 200
    assert b"Bienvenido" in r.data or b"bienvenido" in r.data.lower()


def test_login_page_returns_200(client):
    """GET /login devuelve 200 y muestra el formulario."""
    r = client.get("/login")
    assert r.status_code == 200
    assert b"login" in r.data.lower() or b"iniciar" in r.data.lower() or b"email" in r.data.lower()


def test_user_stories_requires_login(client):
    """GET /user-stories requiere autenticación (redirige a login)."""
    r = client.get("/user-stories", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert "login" in r.location.lower()


def test_user_stories_returns_200_when_authenticated(client, app, usuario):
    """GET /user-stories devuelve 200 cuando el usuario está logueado."""
    with app.app_context():
        client.post("/login", data={"email": usuario.email, "password": "test123"}, follow_redirects=True)
    r = client.get("/user-stories")
    assert r.status_code == 200
    assert b"Historias" in r.data or b"historias" in r.data or b"user" in r.data.lower()


def test_post_user_stories_without_prompt_redirects_with_error(client, app, usuario):
    """POST /user-stories sin prompt redirige a user-stories (validación)."""
    with app.app_context():
        client.post("/login", data={"email": usuario.email, "password": "test123"}, follow_redirects=True)
    r = client.post("/user-stories", data={"prompt": ""}, follow_redirects=True)
    assert r.status_code == 200
    # Sigue en la misma vista; el mensaje flash puede indicar error
    assert b"Historias" in r.data or b"historias" in r.data


def test_user_story_tasks_requires_login(client, app):
    """GET /user-stories/1/tasks requiere autenticación."""
    r = client.get("/user-stories/1/tasks", follow_redirects=False)
    assert r.status_code in (302, 303)


def test_user_story_tasks_404_when_not_found(client, app, usuario):
    """GET /user-stories/99999/tasks devuelve 404 si la historia no existe."""
    with app.app_context():
        client.post("/login", data={"email": usuario.email, "password": "test123"}, follow_redirects=True)
    r = client.get("/user-stories/99999/tasks", follow_redirects=False)
    assert r.status_code == 404


def test_generate_tasks_requires_login(client):
    """POST /user-stories/1/generate-tasks requiere autenticación."""
    r = client.post("/user-stories/1/generate-tasks", follow_redirects=False)
    assert r.status_code in (302, 303)

