import pytest

from tests.conftest import USERS, assert_error_shape


pytestmark = pytest.mark.asyncio


async def test_login_returns_bearer_token(anon):
    result = await anon.post("/auth/token", json={"username": "alice", "password": USERS["alice"]})
    assert result.status_code == 200
    assert result.json()["token_type"] == "bearer"
    assert result.json()["access_token"]


async def test_wrong_password_is_rejected(anon):
    result = await anon.post("/auth/token", json={"username": "alice", "password": "wrong"})
    assert result.status_code == 401
    assert result.headers["WWW-Authenticate"] == "Bearer"
    assert_error_shape(result.json(), "UNAUTHORIZED")


async def test_unknown_user_is_rejected(anon):
    result = await anon.post("/auth/token", json={"username": "unknown", "password": "wrong"})
    assert result.status_code == 401
    assert_error_shape(result.json(), "UNAUTHORIZED")


async def test_empty_password_is_invalid(anon):
    result = await anon.post("/auth/token", json={"username": "alice", "password": ""})
    assert result.status_code == 422
    assert_error_shape(result.json(), "VALIDATION_ERROR")


async def test_two_logins_issue_independent_tokens(anon):
    credentials = {"username": "alice", "password": USERS["alice"]}
    first = await anon.post("/auth/token", json=credentials)
    second = await anon.post("/auth/token", json=credentials)
    tokens = [first.json()["access_token"], second.json()["access_token"]]
    assert tokens[0] != tokens[1]
    for token in tokens:
        result = await anon.get("/resources", headers={"Authorization": f"Bearer {token}"})
        assert result.status_code == 200
