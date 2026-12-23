# Бронирование переговорных

Стартовый проект на FastAPI для бронирования переговорных комнат.

## Запуск в Docker

Запустите Docker Desktop с интеграцией WSL для Ubuntu. Выполняйте команды из корня проекта в Ubuntu. При первом запуске создайте `.env` из шаблона.

```bash
cp -n .env.example .env
```

Заполните `POSTGRES_PASSWORD` в `.env` и запустите проект.

```bash
docker compose up --build --wait
```

API по умолчанию доступен на `http://127.0.0.1:8000`. Документация находится по пути `/docs`, проверка запуска — по пути `/health`. Чтобы изменить порт на компьютере, задайте `API_PORT` в `.env`.

## Настройки PostgreSQL

Все сервисы получают переменные из `.env`. Параметры подключения заданы в `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER` и `POSTGRES_PASSWORD`. Значение `POSTGRES_HOST=db` указывает на сервис PostgreSQL внутри сети Compose.

После готовности базы сервис `migrate` выполняет `alembic upgrade head`. После успешного завершения миграций Compose запускает API. Чтобы увидеть статус сервиса миграций после его завершения, выполните `docker compose ps -a`. Чтобы остановить контейнеры с сохранением данных PostgreSQL, выполните `docker compose down`.

## Тестовые пользователи

В локальной базе после миграций создайте `alice`, `bob` и `admin` отдельной командой.

```bash
docker compose run --rm migrate python -m app.seed_users
```

Сид использует тестовые пароли из задания и сохраняет в базе их хеши. При повторном запуске существующие аккаунты сохраняются.

## Структура

- `app/main.py` — точка входа FastAPI.
- `app/routers/` — HTTP-маршруты.
- `app/services/` — бизнес-логика.
- `app/repositories/` — доступ к данным.
- `app/database.py` — декларативная база SQLAlchemy и параметры подключения.
- `migrations/` — миграции Alembic.
