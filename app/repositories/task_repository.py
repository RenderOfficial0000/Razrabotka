from app import db
from app.models import Task


class TaskRepository:
    @staticmethod
    def get_by_id(task_id):
        return Task.query.get(task_id)

    @staticmethod
    def get_paginated(page=1, per_page=10, user_id=None, is_admin=False,
                      completed=None, priority=None, status=None):
        query = Task.query
        if not is_admin and user_id is not None:
            query = query.filter(Task.user_id == user_id)
        if completed is not None:
            query = query.filter(Task.is_completed == completed)
        if priority:
            query = query.filter(Task.priority == priority)
        if status:
            query = query.filter(Task.status == status)
        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def get_all_for_user(user_id=None, is_admin=False):
        if is_admin:
            return Task.query.all()
        return Task.query.filter_by(user_id=user_id).all()

    @staticmethod
    def update_status(task, new_status):
        task.status = new_status
        task.is_completed = (new_status == 'done')
        db.session.commit()
        return task

    @staticmethod
    def count():
        return Task.query.count()