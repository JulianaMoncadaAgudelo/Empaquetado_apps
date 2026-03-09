"""
Modelos SQLAlchemy para la aplicación.
- UserStory: historias de usuario (id, project, role, goal, reason, description, priority, story_points, effort_hours, created_at).
- Task: tareas con asociación many-to-one a UserStory (id, title, description, priority, effort_hours, status, assigned_to, user_story_id, created_at).
"""
from datetime import datetime
from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuario'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    es_admin = db.Column(db.Boolean, default=False)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class UserStory(db.Model):
    """Historia de usuario. created_at se crea automáticamente a nivel de BD."""
    __tablename__ = 'user_story'
    id = db.Column(db.Integer, primary_key=True)
    project = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    goal = db.Column(db.String(500), nullable=False)
    reason = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), default='media')  # baja, media, alta, bloqueante
    story_points = db.Column(db.Integer, nullable=True)  # 1-8
    effort_hours = db.Column(db.Numeric(10, 2), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tareas = db.relationship('Task', backref='user_story', lazy=True, cascade='all, delete-orphan')


class Task(db.Model):
    """
    Tarea (many-to-one con UserStory). created_at se crea automáticamente a nivel de BD.
    Tabla 'tarea' y columna 'fecha_creacion' en BD por compatibilidad con esquema existente.
    """
    __tablename__ = 'tarea'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.String(20), default='media')  # baja, media, alta, bloqueante
    effort_hours = db.Column(db.Numeric(10, 2), nullable=True)
    status = db.Column(db.String(20), default='pendiente')  # pendiente, en_progreso, en_revision, completada
    assigned_to = db.Column(db.String(100), nullable=True)
    category = db.Column(db.String(50), nullable=True)
    risk_analysis = db.Column(db.Text, nullable=True)
    risk_mitigation = db.Column(db.Text, nullable=True)
    creador_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    user_story_id = db.Column(db.Integer, db.ForeignKey('user_story.id'), nullable=True)
    created_at = db.Column('fecha_creacion', db.DateTime, default=datetime.utcnow)

    creador = db.relationship('Usuario', foreign_keys=[creador_id], backref='tareas_creadas')

