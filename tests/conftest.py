"""
Configuración de pytest y fixtures para pruebas de la aplicación Flask.
"""
import pytest
from app import app as flask_app
from config import TestingConfig
from extensions import db
from models import Usuario


@pytest.fixture
def app():
    """Aplicación Flask con configuración de pruebas y BD en memoria."""
    flask_app.config.from_object(TestingConfig)
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.drop_all()


@pytest.fixture
def client(app):
    """Cliente de prueba para peticiones HTTP."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Runner para invocar comandos CLI."""
    return app.test_cli_runner()


@pytest.fixture
def usuario(app):
    """Crea un usuario administrador en la BD de pruebas."""
    with app.app_context():
        u = Usuario(
            nombre="Admin Test",
            email="admin@test.com",
            es_admin=True
        )
        u.set_password("test123")
        db.session.add(u)
        db.session.commit()
        db.session.refresh(u)
        return u

