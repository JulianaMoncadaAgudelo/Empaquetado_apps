"""
Configuración de la aplicación Flask.
Soporta MySQL (local o Azure) y SQLite como fallback.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def get_database_uri():
    """
    Obtiene la URI de conexión a la base de datos.
    - Si está definida DATABASE_URL (MySQL local o Azure), se usa esa.
    - Si no, se usa SQLite por defecto (tareas.db).
    """
    # MySQL: local o Azure
    # Ejemplo local: mysql+pymysql://usuario:password@localhost:3306/nombre_bd
    # Ejemplo Azure: mysql+pymysql://usuario:password@servidor.mysql.database.azure.com:3306/nombre_bd
    url = os.environ.get("DATABASE_URL")
    if url:
        # Asegurar que se use el driver PyMySQL para MySQL
        if url.startswith("mysql://"):
            url = url.replace("mysql://", "mysql+pymysql://", 1)
        return url
    return "sqlite:///tareas.db"


class Config:
    """Configuración base de la aplicación."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "tu-clave-secreta-aqui-cambiar-en-produccion")
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestingConfig(Config):
    """Configuración para pruebas: BD en memoria."""
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    TESTING = True
    WTF_CSRF_ENABLED = False

