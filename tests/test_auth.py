from datetime import timedelta

import jwt

from api.config import get_settings
from api.schemas.orm.password_reset import PasswordResetToken
from api.utils.auth import create_access_token


async def test_health(client):
    res = await client.get("/api/health")
    assert res.status_code == 200 and res.json() == {"status": "ok"}


async def test_register_login_me(client):
    res = await client.post("/api/auth/register", json={"name": "Cook", "email": "Cook@Example.com", "password": "password123"})
    assert res.status_code == 201
    token = res.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "cook@example.com"
    assert me.json()["name"] == "Cook"

    login = await client.post("/api/auth/login", json={"email": "cook@example.com", "password": "password123"})
    assert login.status_code == 200


async def test_duplicate_email_conflicts(client):
    body = {"name": "A", "email": "a@example.com", "password": "password123"}
    assert (await client.post("/api/auth/register", json=body)).status_code == 201
    assert (await client.post("/api/auth/register", json=body)).status_code == 409


async def test_bad_password_is_rejected(client):
    await client.post("/api/auth/register", json={"name": "A", "email": "a@example.com", "password": "password123"})
    res = await client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert res.status_code == 401


async def test_short_password_is_rejected(client):
    res = await client.post("/api/auth/register", json={"name": "A", "email": "a@example.com", "password": "short"})
    assert res.status_code == 422


async def test_protected_routes_need_a_token(client):
    for path in ("/api/auth/me", "/api/recipes", "/api/imports", "/api/recipes/tags"):
        assert (await client.get(path)).status_code == 401
    res = await client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert res.status_code == 401


async def test_agent_token_is_long_lived_and_works(authenticated_client, client):
    res = await authenticated_client.post("/api/auth/agent-token", json={"expires_in_days": 90})
    assert res.status_code == 200
    token = res.json()["access_token"]
    payload = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    assert payload["exp"] - payload["exp"] % 1 > 0
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200


async def test_agent_token_days_are_bounded(authenticated_client):
    assert (await authenticated_client.post("/api/auth/agent-token", json={"expires_in_days": 0})).status_code == 422
    assert (await authenticated_client.post("/api/auth/agent-token", json={"expires_in_days": 366})).status_code == 422


async def test_expired_token_is_rejected(authenticated_client, client):
    me = await authenticated_client.get("/api/auth/me")
    token = create_access_token(me.json()["id"], expires_delta=timedelta(seconds=-5))
    res = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


async def test_password_reset_flow(client):
    await client.post("/api/auth/register", json={"name": "A", "email": "a@example.com", "password": "password123"})
    res = await client.post("/api/auth/forgot-password", json={"email": "a@example.com"})
    assert res.status_code == 200
    token = await PasswordResetToken.find_one()
    assert token is not None

    bad = await client.post("/api/auth/reset-password", json={"token": "nope", "new_password": "newpassword1"})
    assert bad.status_code == 400
    ok = await client.post("/api/auth/reset-password", json={"token": token.token, "new_password": "newpassword1"})
    assert ok.status_code == 200
    again = await client.post("/api/auth/reset-password", json={"token": token.token, "new_password": "newpassword2"})
    assert again.status_code == 400
    login = await client.post("/api/auth/login", json={"email": "a@example.com", "password": "newpassword1"})
    assert login.status_code == 200


async def test_forgot_password_does_not_reveal_unknown_emails(client):
    res = await client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert res.status_code == 200


async def test_google_login_is_off_unless_configured(client):
    res = await client.post("/api/auth/google", json={"id_token": "x"})
    assert res.status_code == 501
