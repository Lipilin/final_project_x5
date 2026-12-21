# Бронирование переговорных

Стартовый проект на FastAPI для бронирования переговорных комнат.

## Запуск в Docker

Запустите Docker Desktop и включите интеграцию с Ubuntu. Команды выполняйте из корня проекта в WSL. При первом запуске создайте `.env` из `.env.example` и заполните `POSTGRES_PASSWORD` своим локальным паролем.

```bash
cp -n .env.example .env
docker compose up --build --wait
```

API доступен на `http://127.0.0.1:8000`, документация — по пути `/docs`, проверка запуска — по пути `/health`. Если порт 8000 занят, задайте другой `API_PORT` в `.env`.

Сервис `migrate` применяет миграции после готовности PostgreSQL. При успешном завершении внешний статус этого сервиса отображается как `Exited (0)`. Чтобы остановить контейнеры с сохранением данных PostgreSQL, выполните `docker compose down`.

## Запуск в WSL без Docker

Для запуска из корня проекта нужен Python 3.12.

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

В Docker используется PostgreSQL 17. При запуске без Docker строка подключения задаётся через `DATABASE_URL` в окружении или в `.env`. Значение по умолчанию использует SQLite.

После добавления моделей импортируйте их в `migrations/env.py`, чтобы Alembic видел таблицы при генерации миграций. Для локального применения миграций выполните команду ниже.

```bash
python -m alembic upgrade head
```
