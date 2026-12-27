import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel

from ..auth import (
    BROWSER_COOKIE,
    BROWSER_MARKER,
    create_api_key,
    get_current_user,
    hash_api_key,
    require_same_origin,
)
from ..config import settings
from ..database import get_pool
from ..middleware import limiter
from ..models import (
    ApiKeyCreateRequest,
    ApiKeyCreateResponse,
    ApiKeyInfo,
    LoginRequest,
    UserProfile,
    UserRegisterRequest,
    UserRegisterResponse,
    UserUpdateRequest,
)
from ..services import email_verification_service, user_service
from ..services.email_service import send_enterprise_lead_email

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/users", tags=["users"])

_CLI_AUTH_TTL_INTERVAL = user_service.CLI_AUTH_TTL_INTERVAL


def _require_password_auth() -> None:
    if settings.AUTH0_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password auth is disabled; use Auth0",
        )


def _browser_login(request: Request) -> bool:
    _require_password_auth()
    if request.headers.get("x-stash-browser") != "1":
        return False
    require_same_origin(request)
    return True


def _login_key(request: Request, response: Response, api_key: str, browser: bool) -> str:
    if not browser:
        return api_key
    response.set_cookie(
        BROWSER_COOKIE,
        api_key,
        httponly=True,
        secure=settings.PUBLIC_URL.startswith("https://") or request.url.scheme == "https",
        samesite="strict",
        path="/api/v1",
    )
    response.headers["Cache-Control"] = "no-store"
    return BROWSER_MARKER


@router.post("/register", response_model=UserRegisterResponse, status_code=201)
@limiter.limit("5/minute")
async def register(request: Request, req: UserRegisterRequest, response: Response):
    browser = _browser_login(request)
    try:
        user, api_key = await user_service.register_user(
            name=req.name,
            display_name=req.display_name,
            description=req.description,
            password=req.password,
            email=req.email,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    if req.email:
        # Guarded like the welcome email: a mail-provider outage must not
        # fail signup — the token row still lands, and resend recovers.
        try:
            await email_verification_service.start(user["id"], req.email)
        except Exception as exc:
            logger.warning("verification email failed exception_type=%s", type(exc).__name__)
    return UserRegisterResponse(
        id=user["id"],
        name=user["name"],
        display_name=user["display_name"],
        api_key=_login_key(request, response, api_key, browser),
    )


@router.post("/verify-email")
@limiter.limit("10/minute")
async def verify_email(request: Request, body: dict):
    """Consume an emailed verification token. Unauthenticated — the link is
    clicked from any browser. Sets `users.email_verified`, the trust anchor
    for derived workspace membership."""
    token = str(body.get("token") or "")
    if not token:
        raise HTTPException(status_code=400, detail="token is required")
    if not await email_verification_service.confirm(token):
        raise HTTPException(
            status_code=400,
            detail="This verification link is invalid, expired, or superseded — "
            "request a new one and use the latest email.",
        )
    return {"verified": True}


@router.post("/me/verify-email", status_code=202)
@limiter.limit("5/minute")
async def resend_verification_email(
    request: Request, current_user: dict = Depends(get_current_user)
):
    """Send (or re-send) the caller's verification email."""
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT email, email_verified FROM users WHERE id = $1", current_user["id"]
    )
    if not row["email"]:
        raise HTTPException(status_code=400, detail="No email on this account to verify.")
    if row["email_verified"]:
        raise HTTPException(status_code=400, detail="Email is already verified.")
    await email_verification_service.start(current_user["id"], row["email"])
    return {"sent_to": row["email"]}


@router.post("/login", response_model=UserRegisterResponse)
@limiter.limit("10/minute")
async def login(request: Request, req: LoginRequest, response: Response):
    browser = _browser_login(request)
    try:
        user, api_key = await user_service.authenticate_by_password(
            name=req.name, password=req.password
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    return UserRegisterResponse(
        id=user["id"],
        name=user["name"],
        display_name=user["display_name"],
        api_key=_login_key(request, response, api_key, browser),
    )


@router.post("/browser-session")
@limiter.limit("10/minute")
async def upgrade_browser_session(
    request: Request, response: Response, current_user: dict = Depends(get_current_user)
):
    """Move a previous self-hosted password login into its HttpOnly cookie."""
    _require_password_auth()
    require_same_origin(request)
    key = request.headers["authorization"].partition(" ")[2]
    if current_user["key_type"] != "password" or not key.startswith(("st_", "mc_")):
        raise HTTPException(status_code=403, detail="A password login is required")
    return {"session": _login_key(request, response, key, browser=True)}


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserProfile(**current_user)


@router.post("/logout", status_code=204)
async def logout(
    request: Request, response: Response, current_user: dict = Depends(get_current_user)
):
    """Revoke the API key that authenticated this request. The caller must
    also drop the key client-side — this just ensures the key can't be reused
    if it was captured elsewhere."""
    if request.headers.get("authorization") == f"Bearer {BROWSER_MARKER}":
        response.delete_cookie(BROWSER_COOKIE, path="/api/v1", httponly=True, samesite="strict")
    key_id = current_user.get("key_id")
    if not key_id:
        return None

    from ..database import get_pool

    pool = get_pool()
    await pool.execute(
        "UPDATE user_api_keys SET revoked_at = now() WHERE id = $1 AND revoked_at IS NULL",
        key_id,
    )
    return None


@router.patch("/me", response_model=UserProfile)
async def update_me(req: UserUpdateRequest, current_user: dict = Depends(get_current_user)):
    if req.password is not None:
        _require_password_auth()
    try:
        updated = await user_service.update_user(
            user_id=current_user["id"],
            display_name=req.display_name,
            description=req.description,
            password=req.password,
            current_password=req.current_password,
            current_key_id=current_user.get("key_id"),
            role=req.role,
            referral_source=req.referral_source,
            use_case=req.use_case,
            plan_intent=req.plan_intent,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req.plan_intent and "enterprise" in req.plan_intent.lower():
        try:
            send_enterprise_lead_email(updated["name"], updated.get("email"))
        except Exception as exc:
            logger.warning("enterprise lead email failed exception_type=%s", type(exc).__name__)
    return UserProfile(**updated)


class RedeemCodeRequest(BaseModel):
    code: str


@router.post("/me/redeem-code")
@limiter.limit("10/minute")
async def redeem_code(
    request: Request, req: RedeemCodeRequest, current_user: dict = Depends(get_current_user)
):
    """Redeem an access code (e.g. a hackathon code): grants the code's plan.

    The use is consumed atomically, so a shared code with max_uses can't be
    over-redeemed by a race."""
    code = req.code.strip().lower()
    if not code:
        raise HTTPException(status_code=400, detail="Enter a code")
    pool = get_pool()
    already = await pool.fetchval(
        "SELECT redeemed_code FROM users WHERE id = $1", current_user["id"]
    )
    if already:
        raise HTTPException(status_code=409, detail="This account already redeemed a code")
    plan = await pool.fetchval(
        """
        UPDATE redeem_codes SET use_count = use_count + 1
        WHERE code = $1
          AND (expires_at IS NULL OR expires_at > now())
          AND (max_uses IS NULL OR use_count < max_uses)
        RETURNING plan
        """,
        code,
    )
    if plan is None:
        exists = await pool.fetchval("SELECT 1 FROM redeem_codes WHERE code = $1", code)
        if exists:
            raise HTTPException(status_code=410, detail="This code has expired or is used up")
        raise HTTPException(status_code=404, detail="Unknown code")
    await pool.execute(
        "UPDATE users SET plan = $2, redeemed_code = $3 WHERE id = $1",
        current_user["id"],
        plan,
        code,
    )
    return {"plan": plan}


# ---------------------------------------------------------------------------
# API keys — list and revoke
# ---------------------------------------------------------------------------


@router.get("/me/keys", response_model=list[ApiKeyInfo])
async def list_my_keys(current_user: dict = Depends(get_current_user)):
    from ..database import get_pool

    pool = get_pool()
    rows = await pool.fetch(
        "SELECT id, name, access, created_at, last_used_at "
        "FROM user_api_keys "
        "WHERE user_id = $1 AND revoked_at IS NULL "
        "ORDER BY created_at DESC",
        current_user["id"],
    )
    return [ApiKeyInfo(**dict(r)) for r in rows]


@router.post("/me/keys", response_model=ApiKeyCreateResponse, status_code=201)
@limiter.limit("10/minute")
async def create_my_key(
    request: Request,
    req: ApiKeyCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Mint a new API key for the current user. The raw key is returned once
    and never shown again; only its hash is stored."""
    from ..database import get_pool

    api_key = await create_api_key(
        current_user["id"], name=req.name, key_type="manual", access=req.access
    )
    pool = get_pool()
    from ..auth import hash_api_key

    row = await pool.fetchrow(
        "SELECT id, name, access, created_at FROM user_api_keys WHERE key_hash = $1",
        hash_api_key(api_key),
    )
    return ApiKeyCreateResponse(
        id=row["id"],
        name=row["name"],
        access=row["access"],
        api_key=api_key,
        created_at=row["created_at"],
    )


@router.delete("/me/keys/{key_id}", status_code=204)
async def revoke_my_key(key_id: str, current_user: dict = Depends(get_current_user)):
    from ..database import get_pool

    pool = get_pool()
    result = await pool.execute(
        "UPDATE user_api_keys SET revoked_at = now() "
        "WHERE id = $1 AND user_id = $2 AND revoked_at IS NULL",
        key_id,
        current_user["id"],
    )
    if not result.endswith(" 1"):
        raise HTTPException(status_code=404, detail="Key not found")
    return None


# ---------------------------------------------------------------------------
# CLI browser-based auth flow
# ---------------------------------------------------------------------------


@router.post("/cli-auth/sessions")
@limiter.limit("10/minute")
async def create_cli_auth_session(request: Request):
    """Create a CLI auth session. Returns a session_id the CLI uses to poll.

    Optional body `{"device_name": "..."}` names the key that'll be minted,
    so users can tell devices apart in `stash keys list`.
    """
    pool = get_pool()
    session_id = secrets.token_urlsafe(32)
    device_name = ""
    try:
        body = await request.json()
        device_name = str(body.get("device_name") or "")[:128]
    except Exception:
        pass
    await user_service.cleanup_expired_cli_auth_sessions()
    await pool.execute(
        "INSERT INTO cli_auth_sessions (session_id, device_name) VALUES ($1, $2)",
        session_id,
        device_name,
    )
    return {"session_id": session_id, "device_name": device_name}


@router.get("/cli-auth/sessions/{session_id}")
@limiter.limit("60/minute")
async def poll_cli_auth_session(request: Request, session_id: str):
    """Poll for CLI auth result. Returns pending or complete with api_key."""
    pool = get_pool()
    await user_service.cleanup_expired_cli_auth_sessions()
    # DELETE ... RETURNING makes the claim atomic: a session row is consumed
    # exactly once, either here (key delivered) or by the expiry cleanup (key
    # revoked) — never both, so a delivered key can't be revoked at the TTL
    # boundary by a concurrent cleanup.
    claimed = await pool.fetchrow(
        "DELETE FROM cli_auth_sessions "
        "WHERE session_id = $1 AND api_key IS NOT NULL "
        f"AND created_at > now() - interval '{_CLI_AUTH_TTL_INTERVAL}' "
        "RETURNING api_key, username",
        session_id,
    )
    if claimed:
        return {
            "status": "complete",
            "api_key": claimed["api_key"],
            "username": claimed["username"],
        }
    pending = await pool.fetchval(
        "SELECT 1 FROM cli_auth_sessions "
        f"WHERE session_id = $1 AND created_at > now() - interval '{_CLI_AUTH_TTL_INTERVAL}'",
        session_id,
    )
    if not pending:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    return {"status": "pending"}


@router.post("/cli-auth/sessions/{session_id}/approve")
@limiter.limit("10/minute")
async def approve_cli_auth_session(
    request: Request,
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Approve a CLI session with a freshly-minted key for the current user.

    The browser must be authenticated — we don't trust an `api_key` from the
    request body, because that would let any logged-in tab hand the CLI the
    browser's own session key. Instead we mint a new named key scoped to this
    device, so each CLI install has its own revocable identity.
    """
    # Under managed auth, only an Auth0 browser session (key_id is None) may
    # approve. A CLI key must not be able to mint sibling CLI keys — that
    # would let a leaked key outlive its own revocation.
    if settings.AUTH0_ENABLED and current_user.get("key_id") is not None:
        raise HTTPException(status_code=403, detail="CLI approval requires a browser session")
    pool = get_pool()
    await user_service.cleanup_expired_cli_auth_sessions()
    row = await pool.fetchrow(
        "SELECT device_name, api_key FROM cli_auth_sessions "
        f"WHERE session_id = $1 AND created_at > now() - interval '{_CLI_AUTH_TTL_INTERVAL}'",
        session_id,
    )
    if not row:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    # Approve exactly once. A replayed approve must not mint a second key: the
    # first key's hash would stay active while its plaintext is overwritten,
    # leaving an orphan that the session-based cleanup can never revoke.
    if row["api_key"] is not None:
        return {"status": "approved"}

    device_name = row["device_name"] or "CLI"
    api_key = await create_api_key(current_user["id"], name=f"CLI ({device_name})", key_type="cli")
    result = await pool.execute(
        "UPDATE cli_auth_sessions SET api_key = $1, username = $2 "
        "WHERE session_id = $3 AND api_key IS NULL",
        api_key,
        current_user["name"],
        session_id,
    )
    if result != "UPDATE 1":
        # Lost a concurrent approve race; revoke the key we just minted so it
        # cannot linger unreferenced.
        await pool.execute(
            "UPDATE user_api_keys SET revoked_at = now() "
            "WHERE key_hash = $1 AND revoked_at IS NULL",
            hash_api_key(api_key),
        )
    return {"status": "approved"}
