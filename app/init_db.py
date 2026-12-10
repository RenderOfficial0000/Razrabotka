from app import db, app
from app.models import User

with app.app_context():
    db.create_all()

    # Проверяем, есть ли уже админ, чтобы не создавать дубликат
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', is_admin=True)
        admin.set_password('adminpass')
        db.session.add(admin)
        db.session.commit()
        print("База создана, админ добавлен!")
    else:
        print("База уже существует, админ уже есть.")