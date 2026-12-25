import pytest

from tests.conftest import assert_error_shape, idem, slot


pytestmark = pytest.mark.asyncio


async def test_equipment_round_trip(admin, alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    assert (await alice.get(path)).json()["equipment"] == []
    payload = {"equipment": ["whiteboard", "projector"]}
    saved = await admin.put(path, json=payload)
    assert saved.status_code == 200
    assert saved.json() == {"resource_id": resource["id"], "equipment": ["projector", "whiteboard"]}
    assert (await admin.put(path, json=payload)).json() == saved.json()
    assert (await alice.get(path)).json() == saved.json()


async def test_only_admin_changes_equipment(alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    result = await alice.put(path, json={"equipment": ["projector"]})
    assert result.status_code == 403
    assert_error_shape(result.json(), "FORBIDDEN")


async def test_unknown_equipment_is_rejected(admin, resource):
    path = f"/resources/{resource['id']}/equipment"
    result = await admin.put(path, json={"equipment": ["unknown"]})
    assert result.status_code == 422
    assert_error_shape(result.json(), "VALIDATION_ERROR")


async def test_filter_requires_all_equipment(admin, alice, resource):
    filters = {"equipment": ["projector", "video_conferencing"]}
    before = await alice.get("/resources", params=filters)
    previous_total = before.json()["pagination"]["total"]
    second = await admin.post("/resources", json={"name": "Second", "capacity": 4})
    second_id = second.json()["id"]
    for room_id, items in (
        (resource["id"], ["projector", "video_conferencing"]),
        (second_id, ["projector"]),
    ):
        result = await admin.put(f"/resources/{room_id}/equipment", json={"equipment": items})
        assert result.status_code == 200

    page = await alice.get("/resources", params={**filters, "offset": previous_total})
    assert page.status_code == 200
    assert page.json()["pagination"]["total"] == previous_total + 1
    assert [room["id"] for room in page.json()["data"]] == [resource["id"]]


async def test_active_booking_prevents_equipment_removal(admin, alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    assert (await admin.put(path, json={"equipment": ["whiteboard"]})).status_code == 200
    booking = await alice.post("/bookings", json=slot(resource["id"]), headers=idem())
    assert booking.status_code == 201
    try:
        conflict = await admin.put(path, json={"equipment": []})
        assert conflict.status_code == 409
        assert_error_shape(conflict.json(), "EQUIPMENT_IN_USE")
        assert (await alice.get(path)).json()["equipment"] == ["whiteboard"]
    finally:
        await alice.post(f"/bookings/{booking.json()['id']}/cancel")

    removed = await admin.put(path, json={"equipment": []})
    assert removed.status_code == 200
    assert removed.json()["equipment"] == []
