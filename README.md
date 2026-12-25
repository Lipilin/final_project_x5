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

В WSL из каталога проекта запустите отдельное тестовое окружение.

```bash
dc=(docker compose -p room-booking-test -f compose.yaml -f compose.test.yaml)
"${dc[@]}" up --build --wait
"${dc[@]}" run --rm migrate python -m app.seed_users

python -m pip install -r requirements-dev.txt
BASE_URL=http://127.0.0.1:18000/api/v1 \
CALENDAR_STUB_URL=http://127.0.0.1:19000 \
TEST_DATABASE_URL=postgresql://test_user:local_test_only@127.0.0.1:15432/room_booking_test \
python -m pytest -q
```

Для одной приёмки запустите `python -m pytest tests/acceptance -q` с адресами API и календаря. Без `TEST_DATABASE_URL` фикстуры отменяют через API брони, созданные каждым тестом. Если предыдущий запуск оставил активные брони, прогон с явно указанной тестовой БД очистит их перед первым тестом.

Для полного набора задайте `TEST_DATABASE_URL`, чтобы проверить также ограничение БД и автоотмену. Фикстура очищает брони и их ключи до и после каждого теста. Очистка SQL разрешена только для явно указанной БД с именем на `_test`.

Остановить тестовое окружение можно командой `"${dc[@]}" down`.
