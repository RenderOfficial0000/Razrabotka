from app.models import Project


class ProjectRepository:
    @staticmethod
    def get_paginated(page=1, per_page=10, user_id=None, is_admin=False):
        query = Project.query
        if not is_admin and user_id is not None:
            query = query.filter(Project.user_id == user_id)
        return query.paginate(page=page, per_page=per_page, error_out=False)