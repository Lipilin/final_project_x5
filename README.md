# Бронирование переговорных

API на FastAPI для бронирования переговорных и управления их оборудованием. Неподтверждённая бронь автоматически отменяется после 15 минут ожидания.

## Запуск

В WSL из каталога проекта выполните:

```bash
cp -n .env.example .env
```

Задайте `POSTGRES_PASSWORD` в `.env`, затем запустите сервис и создайте пользователей из задания.

```bash
docker compose up --build --wait
docker compose run --rm migrate python -m app.seed_users
```

Compose применяет миграции перед запуском API. Документация доступна по адресу `http://localhost:8000/docs`. Изменить порт можно через `API_PORT`. Для подключения внешнего производственного календаря задайте `CALENDAR_BASE_URL=https://isdayoff.ru`. При его отказе сервис обращается к календарю в контейнере `calendar`.

Первая стадия Dockerfile устанавливает зависимости в виртуальное окружение. Финальная стадия копирует это окружение и код. Из финального образа Compose запускает API, календарь и миграции от пользователя `app`.

## Тесты

Для полного прогона подключите API к отдельной PostgreSQL с именем, оканчивающимся на `_test`. Из WSL должны быть доступны API, заглушка календаря и эта же БД.

```bash
python -m pip install -r requirements-dev.txt
BASE_URL=http://localhost:8000/api/v1 \
CALENDAR_STUB_URL=http://localhost:9000 \
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/room_booking_test \
python -m pytest -q
```

Перед каждым тестом фикстура удаляет брони и их ключи идемпотентности из явно указанной тестовой БД.
