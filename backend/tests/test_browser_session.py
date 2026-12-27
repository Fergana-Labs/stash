from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from starlette.websockets import WebSocket

from backend import main
from backend.auth import BROWSER_COOKIE, BROWSER_MARKER, resolve_bearer
from backend.config import settings
from backend.routers import machine

from .conftest import unique_name

BROWSER = {"X-Stash-Browser": "1", "Sec-Fetch-Site": "same-origin"}
SESSION = {"Authorization": f"Bearer {BROWSER_MARKER}", "Sec-Fetch-Site": "same-origin"}


async def test_self_hosted_browser_register_login_and_logout(client):
    body = {"name": unique_name(), "password": "securepassword1"}
    registered = await client.post("/api/v1/users/register", json=body, headers=BROWSER)
    assert registered.status_code == 201
    assert registered.json()["api_key"] == BROWSER_MARKER
    key = client.cookies[BROWSER_COOKIE]
    assert key.startswith("st_") and key not in registered.text
    assert registered.headers["cache-control"] == "no-store"
    cookie = registered.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/v1" in cookie
    me = "/api/v1/users/me"
    assert (await client.get(me)).status_code == 401
    assert (await client.get(me, headers=SESSION)).json()["name"] == body["name"]
    for site in ("same-site", "cross-site"):
        headers = {**SESSION, "Sec-Fetch-Site": site}
        assert (await client.get(me, headers=headers)).status_code == 403
    assert (await client.post("/api/v1/users/logout", headers=SESSION)).status_code == 204
    assert BROWSER_COOKIE not in client.cookies
    assert (await client.get(me, headers=SESSION)).status_code == 401
    assert (await client.get(me, headers={"Authorization": f"Bearer {key}"})).status_code == 401
    login = await client.post("/api/v1/users/login", json=body, headers=BROWSER)
    assert login.status_code == 200 and login.json()["api_key"] == BROWSER_MARKER
    assert client.cookies[BROWSER_COOKIE] != key
    assert (await client.get(me, headers=SESSION)).status_code == 200


async def test_browser_cookie_requires_same_origin_and_respects_managed_mode(client, monkeypatch):
    body = {"name": unique_name(), "password": "securepassword1"}
    headers = {"X-Stash-Browser": "1", "Origin": "https://different.example"}
    url = "/api/v1/users/register"
    assert (await client.post(url, json=body, headers=headers)).status_code == 403
    monkeypatch.setattr(settings, "PUBLIC_URL", "https://stash.example")
    headers["Origin"] = settings.PUBLIC_URL
    response = await client.post(url, json=body, headers=headers)
    assert response.status_code == 201 and "Secure" in response.headers["set-cookie"]
    monkeypatch.setattr(settings, "AUTH0_ENABLED", True)
    assert (await client.post("/api/v1/users/login", json=body, headers=BROWSER)).status_code == 403
    assert (await client.get("/api/v1/users/me", headers=SESSION)).status_code == 401


async def test_upgrade_existing_password_login(client):
    registered = await client.post(
        "/api/v1/users/register", json={"name": unique_name(), "password": "securepassword1"}
    )
    key = registered.json()["api_key"]
    headers = {"Authorization": f"Bearer {key}", "Sec-Fetch-Site": "same-origin"}
    url = "/api/v1/users/browser-session"
    assert (
        await client.post(url, headers={**headers, "Sec-Fetch-Site": "cross-site"})
    ).status_code == 403
    assert BROWSER_COOKIE not in client.cookies
    upgrade = await client.post(url, headers=headers)
    assert upgrade.json() == {"session": BROWSER_MARKER} and key not in upgrade.text
    assert client.cookies[BROWSER_COOKIE] == key
    assert (await client.get("/api/v1/users/me", headers=SESSION)).status_code == 200
    assert (await client.post(url, headers=SESSION)).status_code == 403


def test_browser_websocket_requires_same_origin():
    cookie = (b"cookie", f"{BROWSER_COOKIE}=st_example".encode())
    ws = WebSocket(
        {"type": "websocket", "headers": [cookie, (b"sec-fetch-site", b"same-origin")]},
        AsyncMock(),
        AsyncMock(),
    )
    assert resolve_bearer(ws, BROWSER_MARKER) == "st_example"
    other = WebSocket(
        {"type": "websocket", "headers": [cookie, (b"sec-fetch-site", b"cross-site")]},
        AsyncMock(),
        AsyncMock(),
    )
    with pytest.raises(HTTPException) as denied:
        resolve_bearer(other, BROWSER_MARKER)
    assert denied.value.status_code == 403


async def test_terminal_failure_logs_only_exception_class(monkeypatch):
    user_id = uuid4()
    monkeypatch.setattr(
        machine, "authenticate_token", AsyncMock(return_value={"id": user_id, "key_access": "full"})
    )
    monkeypatch.setattr(
        machine.sprite_service, "acquire", AsyncMock(side_effect=RuntimeError("private"))
    )
    logger = Mock()
    monkeypatch.setattr(machine, "logger", logger)
    ws = AsyncMock()
    await machine.terminal(ws, "token")
    ws.close.assert_awaited_once_with(code=1011, reason="Could not reach your computer")
    logger.warning.assert_called_once_with(
        "terminal: failed to open shell exception_type=%s", "RuntimeError"
    )


def test_rate_limit_event_uses_only_route_template(monkeypatch):
    log = Mock()
    monkeypatch.setattr(main.logger, "warning", log)
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/user/private",
            "route": SimpleNamespace(path="/user/{name}"),
            "query_string": b"key=private",
        }
    )
    response = main._rate_limit_exceeded_handler(request, SimpleNamespace(detail="10/minute"))
    assert response.status_code == 429
    log.assert_called_once_with("rate_limit_exceeded method=%s route=%s", "GET", "/user/{name}")
