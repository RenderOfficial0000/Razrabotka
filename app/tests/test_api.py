import pytest
from unittest.mock import patch
from app import app as flask_app, db
from app.models import User, Task, Project

def test_register_user(client):
    response = client.post('/register', data={
        'username': 'newuser',
        'password': 'pass123'
    }, follow_redirects=True)
    assert response.status_code == 200
    text = response.get_data(as_text=True)
    assert 'Регистрация успешна' in text or 'Вход' in text

def test_login_web(client):
    with flask_app.app_context():
        u = User(username='alice')
        u.set_password('secret')
        db.session.add(u)
        db.session.commit()

    response = client.post('/login', data={
        'username': 'alice',
        'password': 'secret'
    }, follow_redirects=True)
    assert response.status_code == 200

def test_api_login_returns_jwt(client):
    with flask_app.app_context():
        u = User(username='bob')
        u.set_password('bobpass')
        db.session.add(u)
        db.session.commit()

    response = client.post('/api/auth/login', json={
        'username': 'bob',
        'password': 'bobpass'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'token' in data
    assert data['user']['username'] == 'bob'


# ========== 4. Запрос без токена → 401 ==========
def test_api_tasks_without_token(client):
    response = client.get('/api/tasks')
    assert response.status_code == 401
    assert response.get_json()['error'] == 'Unauthorized'


# ========== 5. Запрос с валидным токеном → 200 ==========
def test_api_tasks_with_token(client):
    with flask_app.app_context():
        u = User(username='carol')
        u.set_password('carolpass')
        db.session.add(u)
        db.session.commit()

    login_resp = client.post('/api/auth/login', json={
        'username': 'carol',
        'password': 'carolpass'
    })
    token = login_resp.get_json()['token']

    response = client.get('/api/tasks', headers={
        'Authorization': f'Bearer {token}'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'tasks' in data
    assert 'pagination' in data


# ========== 6. Обновление статуса задачи (PUT) ==========
def test_update_task_status_with_mock(client):
    with flask_app.app_context():
        u = User(username='dave')
        u.set_password('davepass')
        db.session.add(u)
        db.session.commit()
        user_id = u.id

        p = Project(name='Test project', user_id=user_id)
        db.session.add(p)
        db.session.commit()

        t = Task(title='Test task', project_id=p.id, user_id=user_id, status='todo')
        db.session.add(t)
        db.session.commit()
        task_id = t.id

    login_resp = client.post('/api/auth/login', json={
        'username': 'dave',
        'password': 'davepass'
    })
    token = login_resp.get_json()['token']

    response = client.put(f'/api/tasks/{task_id}', json={
        'status': 'in_progress'
    }, headers={'Authorization': f'Bearer {token}'})

    assert response.status_code == 200
    data = response.get_json()
    assert data['task']['status'] == 'in_progress'


# ========== 7. Обработка ошибок (404 JSON) ==========
def test_api_404_returns_json(client):
    response = client.get('/api/does-not-exist')
    assert response.status_code == 404
    assert response.get_json()['error'] == 'Not found'


# ========== 8. Мок: проверка, что уведомление вызывается ==========
@patch('app.routes.send_notification_async')
def test_notification_called_on_update(mock_notify, client):
    with flask_app.app_context():
        u = User(username='eve')
        u.set_password('evepass')
        db.session.add(u)
        db.session.commit()
        user_id = u.id

        p = Project(name='Project eve', user_id=user_id)
        db.session.add(p)
        db.session.commit()

        t = Task(title='Eve task', project_id=p.id, user_id=user_id, status='todo')
        db.session.add(t)
        db.session.commit()
        task_id = t.id

    login_resp = client.post('/api/auth/login', json={
        'username': 'eve',
        'password': 'evepass'
    })
    token = login_resp.get_json()['token']

    response = client.put(f'/api/tasks/{task_id}', json={
        'status': 'done'
    }, headers={'Authorization': f'Bearer {token}'})

    assert response.status_code == 200
    mock_notify.assert_called_once()