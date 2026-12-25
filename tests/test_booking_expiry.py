import asyncio
from contextlib import asynccontextmanager

import psycopg
import pytest

from app import main
from tests.conftest import idem, slot


@pytest.mark.asyncio
async def test_lifespan_stops_expiry_before_closing_database(monkeypatch):
    session_factory = object()
    started = asyncio.Event()
    events = []

    @asynccontextmanager
    async def open_sessions():
        try:
            yield session_factory
        finally:
            events.append("database closed")

    async def run_expiry(sessions, bookings):
        assert sessions is session_factory
        started.set()
        try:
            await asyncio.Future()
        finally:
            events.append("expiry stopped")

    monkeypatch.setattr(main, "get_session_factory", open_sessions)
    monkeypatch.setattr(main, "run_booking_expiry", run_expiry)

    async with asyncio.timeout(3):
        async with main.app.router.lifespan_context(main.app):
            await started.wait()
    assert events == ["expiry stopped", "database closed"]


@pytest.mark.asyncio
async def test_expiry_cancels_only_stale_pending_and_releases_slot(
    alice, booking_payload, resource, clear_test_bookings
):
    if clear_test_bookings is None:
        pytest.skip("Для проверки автоотмены нужен TEST_DATABASE_URL")

    async def create(payload):
        response = await alice.post("/bookings", json=payload, headers=idem())
        assert response.status_code == 201, response.text
        return response.json()["id"]

    async def status(booking_id):
        response = await alice.get(f"/bookings/{booking_id}")
        assert response.status_code == 200, response.text
        return response.json()["status"]

    stale_id = await create(booking_payload)
    confirmed_id = await create(slot(resource["id"], hour=11))
    fresh_id = await create(slot(resource["id"], hour=12))
    confirmed = await alice.post(f"/bookings/{confirmed_id}/confirm")
    assert confirmed.status_code == 200, confirmed.text

    async with await psycopg.AsyncConnection.connect(clear_test_bookings) as db:
        await db.execute(
            "UPDATE bookings SET created_at = CURRENT_TIMESTAMP - interval '16 minutes' "
            "WHERE id IN (%s, %s)",
            (stale_id, confirmed_id),
        )

    async with asyncio.timeout(15):
        while await status(stale_id) == "pending":
            await asyncio.sleep(0.2)

    assert await status(stale_id) == "cancelled"
    assert await status(confirmed_id) == "confirmed"
    assert await status(fresh_id) == "pending"
    assert await create(booking_payload) != stale_id
