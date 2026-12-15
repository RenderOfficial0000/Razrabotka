# -*- mode: python ; coding: utf-8 -*-

import certifi
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

# Базовый список скрытых импортов
hidden_imports_list = [
    'flask',
    'flask_sqlalchemy',
    'werkzeug',
    'werkzeug.security',
    'werkzeug.utils',
    'sqlalchemy',
    'sqlalchemy.orm',
    'sqlalchemy.ext',
    'jwt',
    'requests',
    'urllib3',
    'certifi',
    'charset_normalizer',
    'idna',
    'freeaipi',
    'app',
    'app.routes',
    'app.models',
    'app.repositories',
    'app.repositories.user_repository',
    'app.repositories.task_repository',
    'app.repositories.project_repository',
    'app.services',
    'app.services.notifications',
    'app.services.ai_service',
]

# Базовые данные: шаблоны, статика и файл сертификатов
datas_list = [
    ('app/templates', 'templates'),
    ('app/static', 'static'),
    (certifi.where(), 'cacert.pem'),
]

# Автоматически подтягиваем все подмодули freeaipi (провайдеры ИИ)
try:
    hidden_imports_list += collect_submodules('freeaipi')
    datas_list += collect_data_files('freeaipi')
except Exception:
    pass

# Автоматически подтягиваем подмодули Flask и SQLAlchemy
try:
    hidden_imports_list += collect_submodules('flask')
    hidden_imports_list += collect_submodules('flask_sqlalchemy')
except Exception:
    pass


a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=[],
    datas=datas_list,
    hiddenimports=hidden_imports_list,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='HUW',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)