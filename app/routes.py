from datetime import datetime, timedelta
from functools import wraps

import jwt
from flask import (
    render_template, request, redirect, url_for,
    session, flash, abort, jsonify
)

from app import app
from app.repositories.user_repository import UserRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.project_repository import ProjectRepository
from app.services.notifications import send_notification_async
from app.services.ai_service import get_ai_advice

@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Not found", "message": "Ресурс не найден"}), 404
    return render_template('404.html'), 404


@app.errorhandler(403)
def forbidden_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Forbidden", "message": "У вас нет прав на это действие"}), 403
    return "Доступ запрещен", 403

def generate_jwt(user):
    payload = {
        'user_id': user.id,
        'username': user.username,
        'is_admin': user.is_admin,
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }
    return jwt.encode(payload, app.config['JWT_SECRET'], algorithm='HS256')


def decode_jwt(token):
    try:
        return jwt.decode(token, app.config['JWT_SECRET'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = UserRepository.get_by_id(session['user_id'])
        if not user or not user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


def jwt_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({"error": "Unauthorized", "message": "Требуется JWT-токен"}), 401
        token = auth_header.split(' ', 1)[1]
        payload = decode_jwt(token)
        if not payload:
            return jsonify({"error": "Unauthorized", "message": "Недействительный или истёкший токен"}), 401
        request.jwt_user = payload
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return render_template('index.html', title='Welcome')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if UserRepository.get_by_username(username):
            flash('Пользователь с таким именем уже существует', 'error')
            return redirect(url_for('register'))

        UserRepository.create(username, password)
        flash('Регистрация успешна! Теперь войдите.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = UserRepository.get_by_username(username)

        if user is None or not user.check_password(password):
            flash('Неверное имя пользователя или пароль', 'error')
            return redirect(url_for('login'))

        session['user_id'] = user.id
        token = generate_jwt(user)
        session['jwt_token'] = token
        flash('Вы успешно вошли!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('login.html', title='Login')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('jwt_token', None)
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = UserRepository.get_by_id(session['user_id'])
    tasks = TaskRepository.get_all_for_user(user_id=user.id, is_admin=user.is_admin)

    todo_tasks = [t for t in tasks if t.status == 'todo']
    in_progress = [t for t in tasks if t.status == 'in_progress']
    done_tasks = [t for t in tasks if t.status == 'done']

    return render_template(
        'dashboard.html',
        user=user,
        todo_tasks=todo_tasks,
        in_progress=in_progress,
        done_tasks=done_tasks,
        title='Dashboard'
    )


@app.route('/admin')
@admin_required
def admin_panel():
    user_count = UserRepository.count()
    task_count = TaskRepository.count()
    return render_template(
        'admin.html',
        title='Admin Panel',
        user_count=user_count,
        task_count=task_count
    )

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    username = data.get('username')
    password = data.get('password')

    user = UserRepository.get_by_username(username)
    if user is None or not user.check_password(password):
        return jsonify({"error": "Unauthorized", "message": "Неверные учётные данные"}), 401

    token = generate_jwt(user)
    return jsonify({
        "token": token,
        "user": {"id": user.id, "username": user.username, "is_admin": user.is_admin}
    }), 200


@app.route('/api/tasks', methods=['GET'])
@jwt_required
def api_get_tasks():
    payload = request.jwt_user
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    completed_arg = request.args.get('completed')
    completed = None
    if completed_arg is not None:
        completed = completed_arg.lower() == 'true'

    priority = request.args.get('priority')
    status = request.args.get('status')

    pagination = TaskRepository.get_paginated(
        page=page,
        per_page=per_page,
        user_id=payload['user_id'],
        is_admin=payload['is_admin'],
        completed=completed,
        priority=priority,
        status=status
    )

    return jsonify({
        "tasks": [t.to_dict() for t in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_items": pagination.total,
            "total_pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev
        }
    })


@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@jwt_required
def api_update_task(task_id):
    payload = request.jwt_user
    task = TaskRepository.get_by_id(task_id)
    if not task:
        return jsonify({"error": "Not found", "message": "Задача не найдена"}), 404

    if not payload['is_admin'] and task.user_id != payload['user_id']:
        return jsonify({"error": "Forbidden", "message": "Нет прав на изменение этой задачи"}), 403

    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    if new_status not in ('todo', 'in_progress', 'done'):
        return jsonify({"error": "Bad Request", "message": "Некорректный статус"}), 400

    TaskRepository.update_status(task, new_status)

    send_notification_async(
        f"Пользователь {payload['username']} переместил задачу «{task.title}» в статус «{new_status}»"
    )

    return jsonify({"message": "Статус обновлён", "task": task.to_dict()}), 200


@app.route('/api/projects', methods=['GET'])
@jwt_required
def api_get_projects():
    payload = request.jwt_user
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    pagination = ProjectRepository.get_paginated(
        page=page,
        per_page=per_page,
        user_id=payload['user_id'],
        is_admin=payload['is_admin']
    )

    return jsonify({
        "projects": [p.to_dict() for p in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_items": pagination.total,
            "total_pages": pagination.pages
        }
    })


@app.route('/api/ai/advice', methods=['GET'])
@jwt_required
def api_ai_advice():
    payload = request.jwt_user
    tasks = TaskRepository.get_all_for_user(
        user_id=payload['user_id'],
        is_admin=payload['is_admin']
    )
    in_progress = [t for t in tasks if t.status == 'in_progress']
    advice = get_ai_advice(in_progress)
    return jsonify({"advice": advice}), 200