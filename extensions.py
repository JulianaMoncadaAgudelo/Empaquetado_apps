"""
Extensiones de Flask (SQLAlchemy, LoginManager).
Se inicializan sin app y se enlazan con init_app(app) en app.py.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()

