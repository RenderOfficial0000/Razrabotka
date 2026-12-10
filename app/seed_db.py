from app import db, app
from app.models import User, Project, Task
from datetime import datetime
import random

with app.app_context():
    db.create_all()

    # Создаем пользователей
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', is_admin=True)
        admin.set_password('adminpass')
        db.session.add(admin)

    if not User.query.filter_by(username='testuser').first():
        user1 = User(username='testuser', is_admin=False)
        user1.set_password('123')
        db.session.add(user1)

    db.session.commit()

    user = User.query.filter_by(username='testuser').first()
    admin = User.query.filter_by(username='admin').first()

    # Создаем проект
    project = Project(name="Тестовый проект", description="Описание", user_id=user.id)
    db.session.add(project)
    db.session.commit()

    # Создаем 25 задач для testuser (чтобы проверить пагинацию по 10 штук)
    for i in range(1, 26):
        task = Task(
            title=f"Задача {i}",
            description=f"Описание задачи {i}",
            is_completed=random.choice([True, False]),
            priority=random.choice(['low', 'medium', 'high']),
            project_id=project.id,
            user_id=user.id
        )
        db.session.add(task)

    # Создаем пару задач для админа (чтобы проверить, что testuser их не видит)
    admin_project = Project(name="Админский проект", user_id=admin.id)
    db.session.add(admin_project)
    db.session.commit()

    for i in range(1, 6):
        task = Task(
            title=f"Секретная задача {i}",
            project_id=admin_project.id,
            user_id=admin.id,
            is_completed=False,
            priority='high'
        )
        db.session.add(task)

    db.session.commit()
    print("База данных успешно заполнена тестовыми данными!")