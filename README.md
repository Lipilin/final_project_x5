# Бронирование переговорных

Стартовый проект на FastAPI для бронирования переговорных комнат.

## Запуск в WSL

Из корня проекта с Python 3.12:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python -m uvicorn app.main:app --reload
```

Проверка API доступна по адресу `http://127.0.0.1:8000/health`, документация — по адресу `http://127.0.0.1:8000/docs`.

## Структура

- `app/main.py` — точка входа FastAPI.
- `app/routers/` — HTTP-маршруты.
- `app/services/` — бизнес-логика.
- `app/repositories/` — доступ к данным.
- `app/database.py` — декларативная база SQLAlchemy и подключение конфигурации.
- `migrations/` — миграции Alembic.

## База данных

Локальная конфигурация использует SQLite. Строка подключения задаётся через `DATABASE_URL` в окружении или в `.env`. После добавления моделей импортируйте их в `migrations/env.py`, чтобы Alembic видел таблицы при генерации миграций.

```bash
python -m alembic upgrade head
```
