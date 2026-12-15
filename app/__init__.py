import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from flask import Flask, session
from flask_sqlalchemy import SQLAlchemy


def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def get_db_path():
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'app.db')


app = Flask(
    __name__,
    template_folder=get_resource_path('templates'),
    static_folder=get_resource_path('static')
)
app.config['SECRET_KEY'] = 'super-secret-key-12345'
app.config['JWT_SECRET'] = 'jwt-super-secret-key-67890-abcdef'
app.config['JWT_EXPIRATION_HOURS'] = 24
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{get_db_path()}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
    log_dir = os.path.dirname(get_db_path())
    log_path = os.path.join(log_dir, 'app.log')
    file_handler = RotatingFileHandler(
        log_path, maxBytes=10240, backupCount=5, encoding='utf-8'
    )
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('HUW startup')


@app.context_processor
def inject_user():
    from app.repositories.user_repository import UserRepository
    user = None
    if 'user_id' in session:
        user = UserRepository.get_by_id(session['user_id'])
    return dict(
        current_user=user,
        current_user_is_admin=(user.is_admin if user else False)
    )


from app import routes, models

with app.app_context():
    db.create_all()
    from app.models import User, Project, Task

    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', is_admin=True)
        admin.set_password('adminpass')
        db.session.add(admin)

    if not User.query.filter_by(username='testuser').first():
        user = User(username='testuser', is_admin=False)
        user.set_password('123')
        db.session.add(user)

    db.session.commit()

    if Task.query.count() == 0:
        test_user = User.query.filter_by(username='testuser').first()
        admin_user = User.query.filter_by(username='admin').first()

        if test_user:
            project = Project(name='Тестовый проект', description='Для демонстрации', user_id=test_user.id)
            db.session.add(project)
            db.session.commit()

            statuses = ['todo', 'in_progress', 'done']
            priorities = ['low', 'medium', 'high']
            for i in range(1, 16):
                status = statuses[i % 3]
                priority = priorities[i % 3]
                task = Task(
                    title=f'Задача {i}',
                    description=f'Описание задачи {i}',
                    is_completed=(status == 'done'),
                    priority=priority,
                    status=status,
                    project_id=project.id,
                    user_id=test_user.id
                )
                db.session.add(task)

        if admin_user:
            admin_project = Project(name='Админский проект', user_id=admin_user.id)
            db.session.add(admin_project)
            db.session.commit()
            for i in range(1, 6):
                task = Task(
                    title=f'Секретная задача {i}',
                    description='Только для админа',
                    priority='high',
                    status='todo',
                    project_id=admin_project.id,
                    user_id=admin_user.id
                )
                db.session.add(task)

        db.session.commit()