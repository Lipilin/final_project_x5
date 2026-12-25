import psycopg
import pytest

from tests.conftest import idem


@pytest.mark.asyncio
async def test_database_rejects_overlapping_booking(alice, booking_payload, clear_test_bookings):
    if clear_test_bookings is None:
        pytest.skip("Для проверки ограничения нужен TEST_DATABASE_URL")

    response = await alice.post("/bookings", json=booking_payload, headers=idem())
    assert response.status_code == 201, response.text

    async with await psycopg.AsyncConnection.connect(clear_test_bookings) as db:
        with pytest.raises(psycopg.errors.ExclusionViolation) as conflict:
            await db.execute(
                """
                INSERT INTO bookings (resource_id, user_id, starts_at, ends_at, status)
                SELECT resource_id, user_id, starts_at, ends_at, 'confirmed'
                FROM bookings WHERE id = %s
                """,
                (response.json()["id"],),
            )
        assert conflict.value.diag.constraint_name == "bookings_no_overlap"
        await db.rollback()
