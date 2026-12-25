from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from uuid import uuid4

import httpx
import psycopg
import pytest
import pytest_asyncio
from pydantic_settings import BaseSettings


class TestSettings(BaseSettings):
    base_url: str = "http://localhost:8000/api/v1"
    calendar_stub_url: str = "http://localhost:9000"
    test_database_url: str | None = None


settings = TestSettings()
BASE_URL = settings.base_url
CALENDAR_STUB_URL = settings.calendar_stub_url

USERS = {
    "alice": "alice-secret",
    "bob": "bob-secret",
    "admin": "admin-secret",
}

MSK = timezone(timedelta(hours=3))


@pytest.fixture(autouse=True)
def clear_test_bookings() -> Iterator[str | None]:
    url = TestSettings().test_database_url
    if not url:
        yield None
        return
    dbname = psycopg.conninfo.conninfo_to_dict(url).get("dbname", "")
    if not dbname.endswith("_test"):
        raise pytest.UsageError("TEST_DATABASE_URL должен явно указывать базу с суффиксом _test")
    with psycopg.connect(url, autocommit=True) as db:
        if db.info.dbname != dbname:
            raise pytest.UsageError("Подключение установлено к другой базе")
        db.execute("TRUNCATE public.idempotency_keys, public.bookings")
        try:
            yield url
        finally:
            db.execute("TRUNCATE public.idempotency_keys, public.bookings")


@pytest_asyncio.fixture
async def anon() -> httpx.AsyncClient:
    """Клиент без авторизации."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=20.0) as client:
        yield client


async def _token(client: httpx.AsyncClient, username: str) -> str:
    response = await client.post(
        "/auth/token",
        json={"username": username, "password": USERS[username]},
    )
    assert response.status_code == 200, (
        f"POST /auth/token для {username} вернул {response.status_code}. "
        "Проверьте, что сид создаёт пользователей из задания."
    )
    return response.json()["access_token"]


@asynccontextmanager
async def _authorized_client(
    anon: httpx.AsyncClient, username: str, *, cleanup_over_http: bool
) -> AsyncIterator[httpx.AsyncClient]:
    token = await _token(anon, username)
    booking_ids: set[int] = set()

    async def record_booking(response: httpx.Response) -> None:
        request = response.request
        if response.status_code == 201 and request.method == "POST" and request.url.path.endswith("/bookings"):
            await response.aread()
            booking_ids.add(response.json()["id"])

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=20.0,
        headers={"Authorization": f"Bearer {token}"},
        event_hooks={"response": [record_booking]} if cleanup_over_http else None,
    ) as client:
        try:
            yield client
        finally:
            for booking_id in booking_ids:
                response = await client.post(f"/bookings/{booking_id}/cancel")
                if response.status_code == 409:
                    response = await client.get(f"/bookings/{booking_id}")
                    response.raise_for_status()
                    assert response.json()["status"] == "cancelled", response.text
                else:
                    response.raise_for_status()


@pytest_asyncio.fixture
async def alice(anon: httpx.AsyncClient, clear_test_bookings: str | None) -> AsyncIterator[httpx.AsyncClient]:
    async with _authorized_client(anon, "alice", cleanup_over_http=clear_test_bookings is None) as client:
        yield client


@pytest_asyncio.fixture
async def bob(anon: httpx.AsyncClient, clear_test_bookings: str | None) -> AsyncIterator[httpx.AsyncClient]:
    async with _authorized_client(anon, "bob", cleanup_over_http=clear_test_bookings is None) as client:
        yield client


@pytest_asyncio.fixture
async def admin(anon: httpx.AsyncClient, clear_test_bookings: str | None) -> AsyncIterator[httpx.AsyncClient]:
    async with _authorized_client(anon, "admin", cleanup_over_http=clear_test_bookings is None) as client:
        yield client


@pytest_asyncio.fixture
async def resource(admin: httpx.AsyncClient) -> dict[str, Any]:
    """Свежая активная переговорка. Каждый тест получает свою."""
    response = await admin.post(
        "/resources",
        json={"name": f"Room-{uuid4().hex[:8]}", "capacity": 6},
    )
    assert response.status_code == 201, (
        f"POST /resources вернул {response.status_code}, ожидался 201. "
        f"Тело: {response.text[:300]}"
    )
    return response.json()


@pytest_asyncio.fixture
async def inactive_resource(admin: httpx.AsyncClient) -> dict[str, Any]:
    """Деактивированная переговорка."""
    response = await admin.post(
        "/resources",
        json={
            "name": f"Room-off-{uuid4().hex[:8]}",
            "capacity": 4,
            "is_active": False,
        },
    )
    assert response.status_code == 201
    return response.json()


def next_working_day(offset_days: int = 7) -> date:
    """
    Ближайший будний день не раньше чем через offset_days.

    Заглушка календаря считает рабочими днями пн-пт, поэтому тестам достаточно
    пропустить выходные.
    """
    day = date.today() + timedelta(days=offset_days)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def slot(
    resource_id: int,
    hour: int = 10,
    minutes: int = 60,
    day: date | None = None,
) -> dict[str, Any]:
    """Корректное тело запроса на создание брони."""
    day = day or next_working_day()
    starts = datetime.combine(day, time(hour, 0), tzinfo=MSK)
    ends = starts + timedelta(minutes=minutes)
    return {
        "resource_id": resource_id,
        "starts_at": starts.isoformat(),
        "ends_at": ends.isoformat(),
        "comment": "acceptance",
    }


@pytest.fixture
def booking_payload(resource: dict[str, Any]) -> dict[str, Any]:
    return slot(resource["id"])


def idem() -> dict[str, str]:
    """Свежий заголовок идемпотентности."""
    return {"Idempotency-Key": str(uuid4())}


@pytest_asyncio.fixture
async def calendar():
    """
    Управляет режимом заглушки календаря.

    Использование:
        await calendar("fail")   — заглушка отвечает 500
        await calendar("slow")   — заглушка отвечает через 30 секунд
        await calendar("ok")     — нормальный режим

    После теста режим автоматически возвращается в ok.
    """
    async with httpx.AsyncClient(base_url=CALENDAR_STUB_URL, timeout=10.0) as client:

        async def set_mode(mode: str) -> None:
            response = await client.post("/control/mode", json={"mode": mode})
            assert response.status_code == 200, (
                "Заглушка календаря недоступна. Поднимите её командой из задания "
                "и убедитесь, что сервис ходит именно в неё (CALENDAR_BASE_URL)."
            )

        try:
            yield set_mode
        finally:
            await client.post("/control/mode", json={"mode": "ok"})


def assert_error_shape(body: dict[str, Any], expected_code: str | None = None) -> None:
    """Проверяет, что тело ошибки соответствует ErrorResponse из контракта."""
    assert "error" in body, f"В теле ошибки нет ключа error: {body}"
    error = body["error"]
    for field in ("code", "message", "details", "request_id"):
        assert field in error, f"В error нет поля {field}: {error}"
    assert isinstance(error["details"], list), "details должен быть массивом"
    assert isinstance(error["request_id"], str) and error["request_id"], (
        "request_id должен быть непустой строкой"
    )
    if expected_code is not None:
        assert error["code"] == expected_code, (
            f"Ожидался code={expected_code}, получен {error['code']}"
        )
