from app import app, db
from app.models import User, Project, Task
from flask import render_template, request, redirect, url_for, session, flash, abort, jsonify
from functools import wraps
import json


# --- Обработчики ошибок для API ---
@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Not found", "message": "Ресурс не найден"}), 404
    return render_template('404.html'), 404  # Понадобится создать 404.html


@app.errorhandler(403)
def forbidden_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Forbidden", "message": "У вас нет прав на это действие"}), 403
    return "Доступ запрещен", 403


# --- Декоратор для проверки API-авторизации ---
def api_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({"error": "Unauthorized", "message": "Требуется авторизация"}), 401
        return f(*args, **kwargs)

    return decorated_function


# ... (остальные маршруты из прошлого шага: index, register, login, logout, dashboard, admin_panel) ...

# --- API Маршруты ---

@app.route('/api/tasks', methods=['GET'])
@api_login_required
def api_get_tasks():
    user_id = session['user_id']
    user = User.query.get(user_id)

    # 1. Пагинация (по умолчанию страница 1, по 10 штук)
    page = request.args.get('page', 1, type=int)
    per_page = 10

    # 2. Фильтрация
    query = Task.query
    if not user.is_admin:
        # Ограничиваем доступ: обычный пользователь видит только свои задачи
        query = query.filter(Task.user_id == user_id)

    # Фильтр по статусу выполнения (?completed=true/false)
    completed = request.args.get('completed')
    if completed is not None:
        is_completed = completed.lower() == 'true'
        query = query.filter(Task.is_completed == is_completed)

    # Фильтр по приоритету (?priority=high)
    priority = request.args.get('priority')
    if priority:
        query = query.filter(Task.priority == priority)

    # 3. Выполнение запроса с пагинацией
    tasks_pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    tasks_list = [task.to_dict() for task in tasks_pagination.items]

    return jsonify({
        "tasks": tasks_list,
        "pagination": {
            "page": tasks_pagination.page,
            "per_page": tasks_pagination.per_page,
            "total_items": tasks_pagination.total,
            "total_pages": tasks_pagination.pages,
            "has_next": tasks_pagination.has_next,
            "has_prev": tasks_pagination.has_prev
        }
    })


@app.route('/api/projects', methods=['GET'])
@api_login_required
def api_get_projects():
    user_id = session['user_id']
    user = User.query.get(user_id)

    page = request.args.get('page', 1, type=int)
    per_page = 10

    query = Project.query
    if not user.is_admin:
        # Обычный пользователь видит только свои проекты
        query = query.filter(Project.user_id == user_id)

    projects_pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    projects_list = [project.to_dict() for project in projects_pagination.items]

    return jsonify({
        "projects": projects_list,
        "pagination": {
            "page": projects_pagination.page,
            "per_page": projects_pagination.per_page,
            "total_items": projects_pagination.total,
            "total_pages": projects_pagination.pages
        }
    })