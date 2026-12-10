from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
# Секретный ключ для подписи сессионных куки (в реальном проекте берите из .env)
app.config['SECRET_KEY'] = 'super-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Импорт маршрутов (обязательно внизу, чтобы избежать циклических импортов)
from app import routes, models