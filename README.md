# HUW — Канбан-менеджер задач с ИИ-ассистентом

Веб-приложение для управления задачами с Канбан-доской, JWT-аутентификацией,
фоновыми уведомлениями и ИИ-ассистентом **afganistanGPT**.

## Возможности

- Регистрация и вход (JWT-токены)
- Канбан-доска: Todo / In Progress / Done
- Drag-and-Drop с сохранением статуса в БД
- Ролевая модель (админ / обычный пользователь)
- REST API с пагинацией и фильтрацией
- Фоновые уведомления (threading)
- ИИ-ассистент для анализа приоритетов задач
- Логирование в `app.log`

## Стек

- Python 3.12
- Flask, Flask-SQLAlchemy
- SQLite
- PyJWT
- PyInstaller (сборка .exe)

## Установка и запуск (из исходников)

```bash
git clone https://github.com/RenderOfficial0000/Razrabotka.git
cd Razrabotka
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py