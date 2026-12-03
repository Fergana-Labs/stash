"""Tests for Auth0 user provisioning.

The `created` flag is the contract the frontend relies on to route first-time
Auth0 sign-ins into onboarding (instead of dropping them on their scope
like a returning user). If this flag stops distinguishing new from returning
users, new Google-OAuth users silently skip onboarding.
"""

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient

from backend.managed.auth0 import jwt as auth0_jwt
from backend.managed.auth0 import router as auth0_router
from backend.managed.auth0 import users as auth0_users
from backend.managed.auth0.jwt import validate_auth0_token
from backend.managed.auth0.users import get_or_create_user_row_from_auth0

from .conftest import unique_name


async def _managed_auth0_headers(monkeypatch, name: str = "Managed User") -> tuple[dict, dict]:
    sub = f"google-oauth2|{unique_name()}"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub,
        email=f"{unique_name('managed')}@example.com",
        name=name,
    )

    async def fake_validate_auth0_token(token: str) -> dict:
        assert token == "auth0-token"
        return {"sub": sub}

    from backend.config import settings

    monkeypatch.setattr(settings, "AUTH0_ENABLED", True)
    monkeypatch.setattr(auth0_jwt, "validate_auth0_token", fake_validate_auth0_token)
    return user, {"Authorization": "Bearer auth0-token"}


@pytest.mark.asyncio
async def test_managed_profile_returns_platform_flag(client, pool, monkeypatch):
    user, headers = await _managed_auth0_headers(monkeypatch)
    profile = await client.get("/api/v1/users/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["developer_platform_only"] is True
    assert profile.json()["reward_models_enabled"] is True

    await pool.execute("UPDATE users SET developer_platform_only = false WHERE id = $1", user["id"])
    profile = await client.get("/api/v1/users/me", headers=headers)
    assert profile.json()["developer_platform_only"] is False

    await pool.execute("UPDATE users SET reward_models_enabled = false WHERE id = $1", user["id"])
    profile = await client.get("/api/v1/users/me", headers=headers)
    assert profile.json()["reward_models_enabled"] is False
    assert (await client.get("/api/v1/rm/traces", headers=headers)).status_code == 404


@pytest.mark.asyncio
async def test_first_session_provision_reports_created(pool):
    sub = f"google-oauth2|{unique_name()}"
    user, created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="New Person"
    )
    assert created is True
    assert (
        await pool.fetchval("SELECT developer_platform_only FROM users WHERE id = $1", user["id"])
        is True
    )


@pytest.mark.asyncio
async def test_repeat_session_provision_reports_not_created(pool):
    sub = f"google-oauth2|{unique_name()}"
    first_user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Returning Person"
    )
    await pool.execute(
        "UPDATE users SET created_at = now() - interval '1 hour' WHERE id = $1",
        first_user["id"],
    )
    _user, created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Returning Person"
    )
    assert created is False


@pytest.mark.asyncio
async def test_google_login_is_trusted_as_verified(pool):
    """A Google connection means Google vouched for the email, so the row must
    be email_verified even when the /userinfo claim didn't come through."""
    sub = f"google-oauth2|{unique_name()}"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub,
        email=f"{unique_name('g')}@example.com",
        name="Google Person",
        email_verified=False,
    )
    verified = await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"])
    assert verified is True


@pytest.mark.asyncio
async def test_returning_google_login_reverifies_stuck_account(pool):
    """An existing Google account left unverified (e.g. predating this fix)
    must flip to verified on the next login even when the returning session's
    /userinfo returns no email."""
    sub = f"google-oauth2|{unique_name()}"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Stuck Google", email_verified=False
    )
    await pool.execute("UPDATE users SET email_verified = false WHERE id = $1", user["id"])

    await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Stuck Google", email_verified=False
    )
    verified = await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"])
    assert verified is True


@pytest.mark.asyncio
async def test_returning_password_login_without_email_does_not_downgrade(pool):
    """A non-Google account that is already verified must not be silently
    downgraded when a later login arrives with no email in the profile."""
    sub = f"auth0|{unique_name()}"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub,
        email=f"{unique_name('p')}@example.com",
        name="Password Person",
        email_verified=True,
    )
    assert await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"]) is True

    await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Password Person", email_verified=False
    )
    verified = await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"])
    assert verified is True


@pytest.mark.asyncio
async def test_immediate_duplicate_session_provision_still_reports_created(pool):
    sub = f"google-oauth2|{unique_name()}"
    await get_or_create_user_row_from_auth0(auth0_sub=sub, email=None, name="Strict Mode Person")
    _user, created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=None, name="Strict Mode Person"
    )
    assert created is True


@pytest.mark.asyncio
async def test_browser_session_provisioning_does_not_mint_api_key(pool):
    sub = f"google-oauth2|{unique_name()}"
    user, created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub,
        email=None,
        name="Browser Session Person",
    )
    assert created is True

    key_count = await pool.fetchval(
        "SELECT count(*) FROM user_api_keys WHERE user_id = $1",
        user["id"],
    )
    assert key_count == 0


@pytest.mark.asyncio
async def test_auth0_exchange_endpoint_does_not_exist():
    """The legacy exchange endpoint minted long-lived API keys for browser
    sessions. It must stay removed — CLI keys come only from explicit
    session approval."""
    app = FastAPI()
    app.include_router(auth0_router)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/auth0/exchange",
            headers={"Authorization": "Bearer auth0-token"},
        )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_managed_auth0_disables_password_registration_and_login(client, monkeypatch):
    from backend.config import settings

    monkeypatch.setattr(settings, "AUTH0_ENABLED", True)

    registered = await client.post(
        "/api/v1/users/register",
        json={
            "name": unique_name("managed_password_register"),
            "display_name": "Managed Password Register",
            "password": "securepassword1",
        },
    )
    logged_in = await client.post(
        "/api/v1/users/login",
        json={"name": unique_name("managed_password_login"), "password": "securepassword1"},
    )

    assert registered.status_code == 403
    assert registered.json()["detail"] == "Password auth is disabled; use Auth0"
    assert logged_in.status_code == 403
    assert logged_in.json()["detail"] == "Password auth is disabled; use Auth0"


@pytest.mark.asyncio
async def test_managed_auth0_disables_profile_password_updates(client, pool, monkeypatch):
    user, headers = await _managed_auth0_headers(monkeypatch, name="Managed Password Update")

    updated = await client.patch(
        "/api/v1/users/me",
        json={"password": "newsecurepassword1", "current_password": "oldsecurepassword1"},
        headers=headers,
    )

    assert updated.status_code == 403
    assert updated.json()["detail"] == "Password auth is disabled; use Auth0"
    assert await pool.fetchval("SELECT password_hash FROM users WHERE id = $1", user["id"]) is None


@pytest.mark.asyncio
async def test_managed_auth0_allows_manual_api_key_creation(client, monkeypatch):
    """Manual keys are how headless/production agents authenticate, so managed
    auth must let users mint them and accept them as bearer tokens."""
    user, headers = await _managed_auth0_headers(monkeypatch, name="Managed Key User")

    created = await client.post(
        "/api/v1/users/me/keys",
        json={"name": "production-agent", "access": "full"},
        headers=headers,
    )

    assert created.status_code == 201
    api_key = created.json()["api_key"]
    assert api_key.startswith("st_")

    me = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == str(user["id"])


@pytest.mark.asyncio
async def test_managed_auth0_rejects_password_api_keys(client, monkeypatch):
    registered = await client.post(
        "/api/v1/users/register",
        json={
            "name": unique_name("managed_legacy_key"),
            "display_name": "Managed Legacy Key User",
            "password": "securepassword1",
        },
    )
    assert registered.status_code == 201
    api_key = registered.json()["api_key"]

    from backend.config import settings

    monkeypatch.setattr(settings, "AUTH0_ENABLED", True)

    me = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {api_key}"},
    )

    assert me.status_code == 401
    assert me.json()["detail"] == "API key is not allowed for managed auth"


@pytest.mark.asyncio
async def test_managed_auth0_allows_approved_cli_device_keys(client, monkeypatch):
    user, headers = await _managed_auth0_headers(monkeypatch, name="Managed CLI User")

    session = await client.post(
        "/api/v1/users/cli-auth/sessions",
        json={"device_name": "webflow-laptop"},
    )
    assert session.status_code == 200
    session_id = session.json()["session_id"]

    approved = await client.post(
        f"/api/v1/users/cli-auth/sessions/{session_id}/approve",
        headers=headers,
    )
    assert approved.status_code == 200

    polled = await client.get(f"/api/v1/users/cli-auth/sessions/{session_id}")
    assert polled.status_code == 200
    body = polled.json()
    assert body["status"] == "complete"
    assert body["api_key"].startswith("st_")

    me = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {body['api_key']}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == str(user["id"])


@pytest.mark.asyncio
async def test_managed_auth0_cli_key_cannot_approve_cli_sessions(client, monkeypatch):
    """A leaked CLI key must not be able to mint sibling CLI keys via the
    approve endpoint — that would let it outlive its own revocation. Only an
    Auth0 browser session may approve."""
    _user, headers = await _managed_auth0_headers(monkeypatch, name="Managed CLI Sibling User")

    first = await client.post(
        "/api/v1/users/cli-auth/sessions",
        json={"device_name": "victim-laptop"},
    )
    approved = await client.post(
        f"/api/v1/users/cli-auth/sessions/{first.json()['session_id']}/approve",
        headers=headers,
    )
    assert approved.status_code == 200
    polled = await client.get(f"/api/v1/users/cli-auth/sessions/{first.json()['session_id']}")
    cli_key = polled.json()["api_key"]

    second = await client.post(
        "/api/v1/users/cli-auth/sessions",
        json={"device_name": "attacker-box"},
    )
    session_id = second.json()["session_id"]

    sibling_approve = await client.post(
        f"/api/v1/users/cli-auth/sessions/{session_id}/approve",
        headers={"Authorization": f"Bearer {cli_key}"},
    )

    assert sibling_approve.status_code == 403
    assert sibling_approve.json()["detail"] == "CLI approval requires a browser session"
    repolled = await client.get(f"/api/v1/users/cli-auth/sessions/{session_id}")
    assert repolled.json()["status"] == "pending"


@pytest.mark.asyncio
async def test_auth0_verifies_signed_access_tokens(monkeypatch):
    issuer = "https://tenant.example.com/"
    audience = "stash-api"
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_DOMAIN", "tenant.example.com")
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_AUDIENCE", audience)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)

    async def fetch_jwks():
        return {"keys": [{**public_jwk, "kid": "kid-1"}]}

    monkeypatch.setattr(auth0_jwt, "_fetch_jwks", fetch_jwks)
    claims = {"sub": "auth0|user", "iss": issuer, "aud": audience}

    def sign(payload):
        return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": "kid-1"})

    assert await validate_auth0_token(sign(claims)) == claims
    for invalid_claims in (
        {"aud": "another-api"},
        {"iss": "another-issuer"},
        {"exp": 1},
        {"at_hash": "id-token-hash"},
    ):
        with pytest.raises(HTTPException) as exc:
            await validate_auth0_token(sign({**claims, **invalid_claims}))
        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid token"


def _auth0_hs256_settings(monkeypatch, *, secret, accept_rs256=True):
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_DOMAIN", "tenant.example.com")
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_AUDIENCE", "stash-api")
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_API_SIGNING_SECRET", secret)
    monkeypatch.setattr(auth0_jwt.settings, "AUTH0_ACCEPT_RS256", accept_rs256)
    return {"sub": "auth0|user", "iss": "https://tenant.example.com/", "aud": "stash-api"}


@pytest.mark.asyncio
async def test_auth0_verifies_hs256_access_tokens_with_the_api_signing_secret(monkeypatch):
    secret = "s" * 48
    claims = _auth0_hs256_settings(monkeypatch, secret=secret, accept_rs256=False)

    async def fetch_jwks():
        raise AssertionError("HS256 verification must not fetch the JWKS")

    monkeypatch.setattr(auth0_jwt, "_fetch_jwks", fetch_jwks)

    assert await validate_auth0_token(jwt.encode(claims, secret, algorithm="HS256")) == claims
    for token in (
        jwt.encode(claims, "x" * 48, algorithm="HS256"),
        jwt.encode({**claims, "aud": "another-api"}, secret, algorithm="HS256"),
        jwt.encode({**claims, "iss": "another-issuer"}, secret, algorithm="HS256"),
        jwt.encode({**claims, "exp": 1}, secret, algorithm="HS256"),
        jwt.encode({**claims, "at_hash": "id-token-hash"}, secret, algorithm="HS256"),
    ):
        with pytest.raises(HTTPException) as exc:
            await validate_auth0_token(token)
        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid token"


@pytest.mark.asyncio
async def test_auth0_rejects_hs256_tokens_when_no_signing_secret_is_set(monkeypatch):
    claims = _auth0_hs256_settings(monkeypatch, secret=None)

    with pytest.raises(HTTPException) as exc:
        await validate_auth0_token(jwt.encode(claims, "s" * 48, algorithm="HS256"))
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_auth0_rejects_rs256_tokens_when_rs256_is_turned_off(monkeypatch):
    claims = _auth0_hs256_settings(monkeypatch, secret="s" * 48, accept_rs256=False)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    async def fetch_jwks():
        raise AssertionError("RS256 is turned off, so the JWKS must not be fetched")

    monkeypatch.setattr(auth0_jwt, "_fetch_jwks", fetch_jwks)
    token = jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "kid-1"})

    with pytest.raises(HTTPException) as exc:
        await validate_auth0_token(token)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_auth0_rejects_other_algorithms(monkeypatch):
    claims = _auth0_hs256_settings(monkeypatch, secret="s" * 48)

    for token in (
        jwt.encode(claims, "s" * 48, algorithm="HS512"),
        jwt.encode(claims, None, algorithm="none"),
    ):
        with pytest.raises(HTTPException) as exc:
            await validate_auth0_token(token)
        assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_welcome_email_failure_logs_only_metadata(monkeypatch):
    captured_logs: list[tuple[str, tuple, dict]] = []

    def fail_welcome_email(email, first_name=None):
        raise RuntimeError(f"email={email} token=secret-token customer transcript")

    def capture_warning(message, *args, **kwargs):
        captured_logs.append((message, args, kwargs))

    monkeypatch.setattr(auth0_users, "send_welcome_email", fail_welcome_email)
    monkeypatch.setattr(auth0_users.logger, "warning", capture_warning)

    await get_or_create_user_row_from_auth0(
        auth0_sub=f"google-oauth2|{unique_name()}",
        email="user@webflow.com",
        name="Webflow User",
    )

    assert captured_logs == [("welcome email failed exception_type=%s", ("RuntimeError",), {})]
    assert "user@webflow.com" not in str(captured_logs)
    assert "secret-token" not in str(captured_logs)
    assert "customer transcript" not in str(captured_logs)


@pytest.mark.asyncio
async def test_verified_auth0_email_grants_derived_membership(pool):
    """Workspace membership is derived from Auth0's email_verified claim and
    nothing else. A verified signup on a workspace domain is a member; an
    unverified one must not be."""
    from backend.services import permission_service, workspace_service

    domain = f"{unique_name('corp')}.com".lower()
    ws = await workspace_service.create_workspace("Corp", domain)

    verified, _ = await get_or_create_user_row_from_auth0(
        auth0_sub=f"google-oauth2|{unique_name()}",
        email=f"a@{domain}",
        name="Verified",
        email_verified=True,
    )
    unverified, _ = await get_or_create_user_row_from_auth0(
        auth0_sub=f"auth0|{unique_name()}",
        email=f"b@{domain}",
        name="Unverified",
        email_verified=False,
    )

    assert await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", verified["id"])
    assert await permission_service.is_workspace_member(ws["scope_user_id"], verified["id"])
    assert not await permission_service.is_workspace_member(ws["scope_user_id"], unverified["id"])


@pytest.mark.asyncio
async def test_returning_login_grants_membership_once_verified(pool):
    """A user who existed before verifying becomes a member on their next
    verified login — the UPDATE path must persist email_verified, which is
    all membership is derived from."""
    from backend.services import permission_service, workspace_service

    domain = f"{unique_name('corp')}.com".lower()
    # A database-connection sub: google-oauth2 subs are force-verified on
    # every login, so only a non-Google user can exist unverified.
    sub = f"auth0|{unique_name()}"
    email = f"late@{domain}"

    user, _ = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=email, name="Late", email_verified=False
    )
    ws = await workspace_service.create_workspace("Corp", domain)
    assert not await permission_service.is_workspace_member(ws["scope_user_id"], user["id"])

    await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=email, name="Late", email_verified=True
    )
    assert await permission_service.is_workspace_member(ws["scope_user_id"], user["id"])


@pytest.mark.asyncio
async def test_returning_db_login_never_downgrades_verified_email(pool):
    """A database-connection user who verified (via our emailed link or
    Auth0's) must STAY verified when a later login's /userinfo omits the
    claim — the claim-absent update used to write email_verified=false."""
    sub = f"auth0|{unique_name()}"
    email = f"{unique_name('pw')}@example.com"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=email, name="Password Person", email_verified=False
    )
    await pool.execute("UPDATE users SET email_verified = true WHERE id = $1", user["id"])

    await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=email, name="Password Person", email_verified=False
    )
    assert await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"])


@pytest.mark.asyncio
async def test_changed_email_resets_verification(pool):
    """Verification vouches for one address. When a login arrives with a
    different email, the flag must reset until the new address is verified."""
    sub = f"auth0|{unique_name()}"
    user, _created = await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=f"{unique_name('a')}@example.com", name="P", email_verified=False
    )
    await pool.execute("UPDATE users SET email_verified = true WHERE id = $1", user["id"])

    await get_or_create_user_row_from_auth0(
        auth0_sub=sub, email=f"{unique_name('b')}@example.com", name="P", email_verified=False
    )
    assert not await pool.fetchval("SELECT email_verified FROM users WHERE id = $1", user["id"])
