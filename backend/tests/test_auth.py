import pytest

from tests.conftest import unique_email


@pytest.mark.asyncio
async def test_register_returns_access_token(api_client):
    _, headers = await api_client.register_user()
    assert headers["Authorization"].startswith("Bearer ")


@pytest.mark.asyncio
async def test_register_duplicate_email_rejected(api_client):
    email, _ = await api_client.register_user()

    response = await api_client.post(
        "/api/auth/register", json={"email": email, "password": "anotherpass123"}
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_rejects_short_password(api_client):
    response = await api_client.post(
        "/api/auth/register", json={"email": unique_email(), "password": "short"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_rejects_invalid_email(api_client):
    response = await api_client.post(
        "/api/auth/register", json={"email": "not-an-email", "password": "testpass123"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_success(api_client):
    email, _ = await api_client.register_user()

    response = await api_client.post(
        "/api/auth/login", json={"email": email, "password": "testpass123"}
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


@pytest.mark.asyncio
async def test_login_wrong_password_rejected(api_client):
    email, _ = await api_client.register_user()

    response = await api_client.post(
        "/api/auth/login", json={"email": email, "password": "wrongpassword"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_email_rejected(api_client):
    response = await api_client.post(
        "/api/auth/login", json={"email": unique_email(), "password": "testpass123"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(api_client):
    response = await api_client.get("/api/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_returns_current_user(api_client):
    _, headers = await api_client.register_user()
    response = await api_client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert "email" in response.json()
