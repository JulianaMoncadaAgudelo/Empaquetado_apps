import os

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import text
from datetime import datetime
from decimal import Decimal

from config import Config
from extensions import db, login_manager
from models import Usuario, UserStory, Task
from services.ai_service import AIService
from schemas import UserStorySchema, UserStorySchemas, TaskSchema, TaskSchemas

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Por favor, inicia sesión para acceder a esta página.'

# Inicializar servicio de IA (gemma3:1b o llama3.2 según disponibilidad)
ai_service = AIService(model="gemma3:1b")


@app.route("/health")
def health():
    """Comprobación de disponibilidad y conexión a la base de datos (monitorización / despliegues)."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok", database="connected"), 200
    except Exception as e:
        return jsonify(status="error", database="unavailable", detail=str(e)), 503


@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

# Rutas de autenticación
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        usuario = Usuario.query.filter_by(email=email).first()
        
        if usuario and usuario.check_password(password):
            login_user(usuario)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Email o contraseña incorrectos', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Las contraseñas no coinciden', 'error')
            return render_template('register.html')
        
        if Usuario.query.filter_by(email=email).first():
            flash('El email ya está registrado', 'error')
            return render_template('register.html')
        
        usuario = Usuario(nombre=nombre, email=email)
        usuario.set_password(password)
        
        # El primer usuario es admin por defecto
        if Usuario.query.count() == 0:
            usuario.es_admin = True
        
        db.session.add(usuario)
        db.session.commit()
        
        flash('Registro exitoso. Por favor, inicia sesión.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada correctamente', 'success')
    return redirect(url_for('login'))

# Rutas principales
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.es_admin:
        tareas = Task.query.order_by(Task.created_at.desc()).all()
    else:
        # Filtrar por assigned_to (string) que coincida con el nombre del usuario
        tareas = Task.query.filter(Task.assigned_to == current_user.nombre).order_by(Task.created_at.desc()).all()
    
    usuarios = Usuario.query.all() if current_user.es_admin else []
    
    estadisticas = {
        'total': len(tareas),
        'pendientes': len([t for t in tareas if t.status == 'pendiente']),
        'en_progreso': len([t for t in tareas if t.status == 'en_progreso']),
        'en_revision': len([t for t in tareas if t.status == 'en_revision']),
        'completadas': len([t for t in tareas if t.status == 'completada'])
    }
    
    return render_template('dashboard.html', tareas=tareas, usuarios=usuarios, estadisticas=estadisticas)

# Rutas de tareas
@app.route('/tareas/nueva', methods=['GET', 'POST'])
@login_required
def nueva_tarea():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        priority = request.form.get('priority', 'media')
        effort_hours = request.form.get('effort_hours')
        status = request.form.get('status', 'pendiente')
        assigned_to = request.form.get('assigned_to', '').strip()
        
        category = request.form.get('category', '').strip()
        risk_analysis = request.form.get('risk_analysis', '').strip()
        risk_mitigation = request.form.get('risk_mitigation', '').strip()
        
        tarea = Task(
            title=title,
            description=description,
            priority=priority,
            effort_hours=Decimal(effort_hours) if effort_hours else None,
            status=status,
            assigned_to=assigned_to if assigned_to else None,
            category=category if category else None,
            risk_analysis=risk_analysis if risk_analysis else None,
            risk_mitigation=risk_mitigation if risk_mitigation else None,
            creador_id=current_user.id
        )
        
        db.session.add(tarea)
        db.session.commit()
        
        flash('Tarea creada exitosamente', 'success')
        return redirect(url_for('dashboard'))
    
    usuarios = Usuario.query.all() if current_user.es_admin else [current_user]
    return render_template('nueva_tarea.html', usuarios=usuarios)

@app.route('/tareas/<int:task_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_tarea(task_id):
    tarea = Task.query.get_or_404(task_id)
    
    # Verificar permisos
    if not current_user.es_admin and tarea.creador_id != current_user.id:
        flash('No tienes permiso para editar esta tarea', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        tarea.title = request.form.get('title')
        tarea.description = request.form.get('description')
        tarea.priority = request.form.get('priority', 'media')
        effort_hours = request.form.get('effort_hours')
        tarea.effort_hours = Decimal(effort_hours) if effort_hours else None
        tarea.status = request.form.get('status', 'pendiente')
        assigned_to = request.form.get('assigned_to', '').strip()
        tarea.assigned_to = assigned_to if assigned_to else None
        category = request.form.get('category', '').strip()
        tarea.category = category if category else None
        risk_analysis = request.form.get('risk_analysis', '').strip()
        tarea.risk_analysis = risk_analysis if risk_analysis else None
        risk_mitigation = request.form.get('risk_mitigation', '').strip()
        tarea.risk_mitigation = risk_mitigation if risk_mitigation else None
        
        db.session.commit()
        flash('Tarea actualizada exitosamente', 'success')
        return redirect(url_for('dashboard'))
    
    usuarios = Usuario.query.all() if current_user.es_admin else [current_user]
    return render_template('editar_tarea.html', tarea=tarea, usuarios=usuarios)

@app.route('/tareas/<int:task_id>/eliminar', methods=['POST'])
@login_required
def eliminar_tarea(task_id):
    tarea = Task.query.get_or_404(task_id)
    
    # Verificar permisos
    if not current_user.es_admin and tarea.creador_id != current_user.id:
        flash('No tienes permiso para eliminar esta tarea', 'error')
        return redirect(url_for('dashboard'))
    
    db.session.delete(tarea)
    db.session.commit()
    flash('Tarea eliminada exitosamente', 'success')
    return redirect(url_for('dashboard'))

@app.route('/tareas/<int:task_id>/cambiar_estado', methods=['POST'])
@login_required
def cambiar_estado_tarea(task_id):
    tarea = Task.query.get_or_404(task_id)
    nuevo_status = request.json.get('status')
    
    if nuevo_status in ['pendiente', 'en_progreso', 'en_revision', 'completada']:
        tarea.status = nuevo_status
        db.session.commit()
        return jsonify({'success': True, 'mensaje': 'Estado actualizado'})
    
    return jsonify({'success': False, 'mensaje': 'Estado inválido'}), 400

# Rutas de usuarios (solo admin)
@app.route('/usuarios')
@login_required
def usuarios():
    if not current_user.es_admin:
        flash('No tienes permiso para acceder a esta página', 'error')
        return redirect(url_for('dashboard'))
    
    usuarios = Usuario.query.all()
    return render_template('usuarios.html', usuarios=usuarios)

@app.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_usuario():
    if not current_user.es_admin:
        flash('No tienes permiso para acceder a esta página', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        password = request.form.get('password')
        es_admin = request.form.get('es_admin') == 'on'
        
        if Usuario.query.filter_by(email=email).first():
            flash('El email ya está registrado', 'error')
            return render_template('nuevo_usuario.html')
        
        usuario = Usuario(nombre=nombre, email=email, es_admin=es_admin)
        usuario.set_password(password)
        
        db.session.add(usuario)
        db.session.commit()
        
        flash('Usuario creado exitosamente', 'success')
        return redirect(url_for('usuarios'))
    
    return render_template('nuevo_usuario.html')

# API REST Endpoints para Tasks
@app.route('/tasks', methods=['POST'])
@login_required
def create_task():
    """Crear una nueva tarea (POST /tasks)"""
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'El campo title es requerido'}), 400
        
        tarea = Task(
            title=data.get('title'),
            description=data.get('description'),
            priority=data.get('priority', 'media'),
            effort_hours=Decimal(str(data.get('effort_hours'))) if data.get('effort_hours') else None,
            status=data.get('status', 'pendiente'),
            assigned_to=data.get('assigned_to'),
            category=data.get('category'),
            risk_analysis=data.get('risk_analysis'),
            risk_mitigation=data.get('risk_mitigation'),
            creador_id=current_user.id
        )
        
        # Validar prioridad
        if tarea.priority not in ['baja', 'media', 'alta', 'bloqueante']:
            return jsonify({'error': 'Prioridad inválida. Debe ser: baja, media, alta, bloqueante'}), 400
        
        # Validar status
        if tarea.status not in ['pendiente', 'en_progreso', 'en_revision', 'completada']:
            return jsonify({'error': 'Status inválido. Debe ser: pendiente, en_progreso, en_revision, completada'}), 400
        
        db.session.add(tarea)
        db.session.commit()
        
        return jsonify({
            'id': tarea.id,
            'title': tarea.title,
            'description': tarea.description,
            'priority': tarea.priority,
            'effort_hours': float(tarea.effort_hours) if tarea.effort_hours else None,
            'status': tarea.status,
            'assigned_to': tarea.assigned_to,
            'category': tarea.category,
            'risk_analysis': tarea.risk_analysis,
            'risk_mitigation': tarea.risk_mitigation,
            'created_at': tarea.created_at.isoformat()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/tasks', methods=['GET'])
@login_required
def get_all_tasks():
    """Obtener todas las tareas (GET /tasks)"""
    try:
        # Los administradores ven todas las tareas, los usuarios solo las asignadas a ellos
        if current_user.es_admin:
            tareas = Task.query.order_by(Task.created_at.desc()).all()
        else:
            tareas = Task.query.filter(
                Task.assigned_to == current_user.nombre
            ).order_by(Task.created_at.desc()).all()
        
        tasks_list = []
        for tarea in tareas:
            tasks_list.append({
                'id': tarea.id,
                'title': tarea.title,
                'description': tarea.description,
                'priority': tarea.priority,
                'effort_hours': float(tarea.effort_hours) if tarea.effort_hours else None,
                'status': tarea.status,
                'assigned_to': tarea.assigned_to,
                'category': tarea.category,
                'risk_analysis': tarea.risk_analysis,
                'risk_mitigation': tarea.risk_mitigation,
                'created_at': tarea.created_at.isoformat()
            })
        
        return jsonify({
            'total': len(tasks_list),
            'tasks': tasks_list
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """Obtener una tarea específica (GET /tasks/<id>)"""
    try:
        tarea = Task.query.get_or_404(task_id)
        
        # Verificar permisos: admin o usuario asignado o creador
        if not current_user.es_admin and tarea.assigned_to != current_user.nombre and tarea.creador_id != current_user.id:
            return jsonify({'error': 'No tienes permiso para acceder a esta tarea'}), 403
        
        return jsonify({
            'id': tarea.id,
            'title': tarea.title,
            'description': tarea.description,
            'priority': tarea.priority,
            'effort_hours': float(tarea.effort_hours) if tarea.effort_hours else None,
            'status': tarea.status,
            'assigned_to': tarea.assigned_to,
            'category': tarea.category,
            'risk_analysis': tarea.risk_analysis,
            'risk_mitigation': tarea.risk_mitigation,
            'created_at': tarea.created_at.isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """Actualizar una tarea (PUT /tasks/<id>)"""
    try:
        tarea = Task.query.get_or_404(task_id)
        
        # Verificar permisos: admin o creador
        if not current_user.es_admin and tarea.creador_id != current_user.id:
            return jsonify({'error': 'No tienes permiso para actualizar esta tarea'}), 403
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No se proporcionaron datos para actualizar'}), 400
        
        # Actualizar campos si están presentes
        if 'title' in data:
            tarea.title = data['title']
        
        if 'description' in data:
            tarea.description = data['description']
        
        if 'priority' in data:
            if data['priority'] not in ['baja', 'media', 'alta', 'bloqueante']:
                return jsonify({'error': 'Prioridad inválida. Debe ser: baja, media, alta, bloqueante'}), 400
            tarea.priority = data['priority']
        
        if 'effort_hours' in data:
            tarea.effort_hours = Decimal(str(data['effort_hours'])) if data['effort_hours'] else None
        
        if 'status' in data:
            if data['status'] not in ['pendiente', 'en_progreso', 'en_revision', 'completada']:
                return jsonify({'error': 'Status inválido. Debe ser: pendiente, en_progreso, en_revision, completada'}), 400
            tarea.status = data['status']
        
        if 'assigned_to' in data:
            tarea.assigned_to = data['assigned_to'] if data['assigned_to'] else None
        
        if 'category' in data:
            tarea.category = data['category'] if data['category'] else None
        
        if 'risk_analysis' in data:
            tarea.risk_analysis = data['risk_analysis'] if data['risk_analysis'] else None
        
        if 'risk_mitigation' in data:
            tarea.risk_mitigation = data['risk_mitigation'] if data['risk_mitigation'] else None
        
        db.session.commit()
        
        return jsonify({
            'id': tarea.id,
            'title': tarea.title,
            'description': tarea.description,
            'priority': tarea.priority,
            'effort_hours': float(tarea.effort_hours) if tarea.effort_hours else None,
            'status': tarea.status,
            'assigned_to': tarea.assigned_to,
            'category': tarea.category,
            'risk_analysis': tarea.risk_analysis,
            'risk_mitigation': tarea.risk_mitigation,
            'created_at': tarea.created_at.isoformat()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """Eliminar una tarea (DELETE /tasks/<id>)"""
    try:
        tarea = Task.query.get_or_404(task_id)
        
        # Verificar permisos: admin o creador
        if not current_user.es_admin and tarea.creador_id != current_user.id:
            return jsonify({'error': 'No tienes permiso para eliminar esta tarea'}), 403
        
        db.session.delete(tarea)
        db.session.commit()
        
        return jsonify({
            'message': 'Task eliminada exitosamente',
            'id': task_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Endpoints de IA
@app.route('/ai/tasks/describe', methods=['POST'])
@login_required
def ai_describe_task():
    """
    Genera una descripción para una tarea usando IA.
    Recibe una tarea con description vacía y genera su description con LLM.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'El campo title es requerido'}), 400
        
        title = data.get('title')
        priority = data.get('priority')
        assigned_to = data.get('assigned_to')
        
        # Generar descripción usando IA
        description = ai_service.generate_description(
            title=title,
            priority=priority,
            assigned_to=assigned_to
        )
        
        # Devolver la tarea con la descripción generada
        result = {
            'title': title,
            'description': description,
            'priority': priority,
            'assigned_to': assigned_to
        }
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ai/tasks/categorize', methods=['POST'])
@login_required
def ai_categorize_task():
    """
    Clasifica una tarea en una categoría usando IA.
    Recibe una tarea sin categoría y la clasifica con LLM.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'El campo title es requerido'}), 400
        
        title = data.get('title')
        description = data.get('description')
        
        # Categorizar usando IA
        category = ai_service.categorize_task(
            title=title,
            description=description
        )
        
        # Devolver la tarea con la categoría generada
        result = data.copy()
        result['category'] = category
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ai/tasks/estimate', methods=['POST'])
@login_required
def ai_estimate_task():
    """
    Estima el esfuerzo en horas para una tarea usando IA.
    Recibe una tarea sin effort_hours y estima su esfuerzo con LLM.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'El campo title es requerido'}), 400
        
        title = data.get('title')
        description = data.get('description')
        category = data.get('category')
        
        # Estimar esfuerzo usando IA
        effort_hours = ai_service.estimate_effort(
            title=title,
            description=description,
            category=category
        )
        
        # Devolver la tarea con el esfuerzo estimado
        result = data.copy()
        result['effort_hours'] = effort_hours
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ai/tasks/audit', methods=['POST'])
@login_required
def ai_audit_task():
    """
    Realiza un análisis de riesgos y genera un plan de mitigación usando IA.
    Recibe una tarea y genera risk_analysis y risk_mitigation con LLM.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'El campo title es requerido'}), 400
        
        title = data.get('title')
        description = data.get('description')
        category = data.get('category')
        priority = data.get('priority')
        effort_hours = data.get('effort_hours')
        
        # Primera petición: Análisis de riesgos
        risk_analysis = ai_service.analyze_risks(
            title=title,
            description=description,
            category=category,
            priority=priority,
            effort_hours=effort_hours
        )
        
        # Segunda petición: Plan de mitigación (usando el análisis de riesgos)
        risk_mitigation = ai_service.generate_mitigation_plan(
            title=title,
            description=description,
            category=category,
            priority=priority,
            effort_hours=effort_hours,
            risk_analysis=risk_analysis
        )
        
        # Devolver la tarea con el análisis y plan de mitigación
        result = data.copy()
        result['risk_analysis'] = risk_analysis
        result['risk_mitigation'] = risk_mitigation
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Endpoints MVC para User Stories
@app.route('/user-stories', methods=['GET'])
@login_required
def user_stories():
    """
    GET /user-stories: Devuelve HTML con listado de historias de usuario
    y textarea para escribir prompt para generar nuevas historias.
    """
    user_stories_list = UserStory.query.order_by(UserStory.created_at.desc()).all()
    return render_template('user-stories.html', user_stories=user_stories_list)

@app.route('/user-stories', methods=['POST'])
@login_required
def create_user_story():
    """
    POST /user-stories: Genera una historia de usuario completa usando IA
    desde un prompt y la almacena en base de datos.
    """
    try:
        prompt = request.form.get('prompt', '').strip()
        
        if not prompt:
            flash('El prompt es requerido', 'error')
            return redirect(url_for('user_stories'))
        
        # Generar historia de usuario usando IA
        user_story_data = ai_service.generate_user_story(prompt)
        
        # Crear objeto UserStory
        user_story = UserStory(
            project=user_story_data.get('project', 'Proyecto sin nombre'),
            role=user_story_data.get('role', 'Usuario'),
            goal=user_story_data.get('goal', ''),
            reason=user_story_data.get('reason', ''),
            description=user_story_data.get('description', ''),
            priority=user_story_data.get('priority', 'media'),
            story_points=user_story_data.get('story_points'),
            effort_hours=Decimal(str(user_story_data.get('effort_hours'))) if user_story_data.get('effort_hours') else None
        )
        
        db.session.add(user_story)
        db.session.commit()
        
        flash('Historia de usuario generada exitosamente', 'success')
        return redirect(url_for('user_stories'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al generar historia de usuario: {str(e)}', 'error')
        return redirect(url_for('user_stories'))

@app.route('/user-stories/<int:user_story_id>/generate-tasks', methods=['POST'])
@login_required
def generate_tasks_from_user_story(user_story_id):
    """
    POST /user-stories/{id}/generate-tasks: Genera tareas para una historia de usuario
    usando IA y las almacena en base de datos asociadas a la historia.
    """
    try:
        user_story = UserStory.query.get_or_404(user_story_id)
        
        # Convertir UserStory a diccionario para el servicio de IA
        user_story_dict = {
            'project': user_story.project,
            'role': user_story.role,
            'goal': user_story.goal,
            'reason': user_story.reason,
            'description': user_story.description,
            'priority': user_story.priority,
            'story_points': user_story.story_points
        }
        
        # Generar tareas usando IA
        tasks_data = ai_service.generate_tasks_from_user_story(user_story_dict)
        
        # Crear objetos Task
        created_tasks = []
        for task_data in tasks_data:
            tarea = Task(
                title=task_data.get('title', 'Task sin título'),
                description=task_data.get('description', ''),
                priority=task_data.get('priority', 'media'),
                effort_hours=Decimal(str(task_data.get('effort_hours'))) if task_data.get('effort_hours') else None,
                status=task_data.get('status', 'pendiente'),
                category=task_data.get('category'),
                user_story_id=user_story.id,
                creador_id=current_user.id
            )
            db.session.add(tarea)
            created_tasks.append(tarea)
        
        db.session.commit()
        
        flash(f'Se generaron {len(created_tasks)} tareas exitosamente', 'success')
        return redirect(url_for('user_story_tasks', user_story_id=user_story_id))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al generar tareas: {str(e)}', 'error')
        return redirect(url_for('user_stories'))

@app.route('/user-stories/<int:user_story_id>/tasks', methods=['GET'])
@login_required
def user_story_tasks(user_story_id):
    """
    GET /user-stories/{id}/tasks: Muestra las tareas asociadas a una historia de usuario.
    """
    user_story = UserStory.query.get_or_404(user_story_id)
    tareas = Task.query.filter_by(user_story_id=user_story_id).order_by(Task.created_at.desc()).all()
    
    return render_template('tasks.html', user_story=user_story, tareas=tareas)

# Inicializar base de datos
def init_db():
    with app.app_context():
        db.create_all()
        print("Base de datos inicializada correctamente")

if __name__ == '__main__':
    init_db()
    debug = os.environ.get("FLASK_DEBUG", "true").lower() in ("1", "true", "yes")
    app.run(debug=debug, host='0.0.0.0', port=5000)

