# Managed overlay

Proprietary code that does not get mirrored to the public OSS repo lives under a `managed/` subdirectory inside each sub-project:

- `backend/managed/` — FastAPI routes, migrations, and helpers that only run in the hosted deployment.
- `frontend/managed/` — Next.js components and middleware that only run in the hosted deployment.

Anything under a `managed/` subdirectory is private-forever: hosted-only features (Auth0, billing, managed infra) live there and never ship to the community version. Code outside these directories is OSS-eligible by default.

## Why the overlay isn't a single top-level `managed/`

Next.js/Turbopack refuses to resolve imports that walk outside the project root, and Docker builds scope context to the sub-project directory. Keeping each overlay local to its sub-project is the only layout that satisfies both. When the public OSS repo is eventually split off via `git subtree`, the filter needs to exclude `*/managed/` rather than a single directory.

## Currently inside

- `backend/managed/auth0/` — Auth0 JWT validation and `/api/v1/auth0/session` provisioning for managed browser and CLI approval flows.
- `backend/managed/migrations/` — separate alembic environment (`alembic_version_managed`) holding `m0001_add_auth0_sub.py`.
- `frontend/managed/auth0/` — Next.js-side Auth0 login button and post-login session provisioning component.

## Running with Auth0

Set these env vars in a managed deploy (in addition to the OSS ones):

```
AUTH0_ENABLED=true
AUTH0_DOMAIN=<tenant>.us.auth0.com
AUTH0_AUDIENCE=<your API identifier>
# Signing secret of the Auth0 API. Set it to verify access tokens signed with HS256.
AUTH0_API_SIGNING_SECRET=<from the Auth0 API's settings>
# Set to false once the Auth0 API signs with HS256, so RS256 tokens are rejected.
AUTH0_ACCEPT_RS256=true

# Next.js SDK (see https://github.com/auth0/nextjs-auth0)
AUTH0_SECRET=<64-hex random bytes>
AUTH0_CLIENT_ID=<from Auth0 dashboard>
AUTH0_CLIENT_SECRET=<from Auth0 dashboard>
APP_BASE_URL=https://www.joinstash.ai

NEXT_PUBLIC_AUTH0_ENABLED=true
NEXT_PUBLIC_API_URL=https://api.joinstash.ai

# Required for managed uploads and copied integration artifacts.
S3_ENDPOINT=https://<account>.r2.cloudflarestorage.com
S3_BUCKET=<bucket>
S3_ACCESS_KEY=<access key>
S3_SECRET_KEY=<secret key>
S3_REGION=auto

# Required for OAuth state and integration tokens. Keep old keys after the
# current primary key while rotating.
INTEGRATIONS_ENCRYPTION_KEY=<fernet primary>,<fernet previous>
```

When `AUTH0_ENABLED=true`, the backend rejects non-HTTPS `PUBLIC_URL` and
`CORS_ORIGINS` values. The Next.js managed Auth0 client also rejects
non-HTTPS `APP_BASE_URL` values. Use HTTPS origins without paths, queries, or
fragments. Managed backend startup also rejects missing or invalid
`INTEGRATIONS_ENCRYPTION_KEY`, incomplete S3 config, and non-HTTPS
`S3_ENDPOINT`. Any configured `*_OAUTH_REDIRECT_URI` must be an HTTPS callback
URL without path params, query strings, or fragments. Localhost redirect URIs
are only for non-managed local development.

`start.sh` runs the managed alembic chain (`backend/managed/alembic.ini`) automatically when `AUTH0_ENABLED=true`.
