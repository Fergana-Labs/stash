# syntax=docker/dockerfile:1.7
# ---------- Stage 1: Install dependencies ----------
FROM node:24-alpine AS deps

WORKDIR /app

# Node 24 bundles npm 11, whose `npm ci` rejects the "sharp" override in
# package.json ("Missing: sharp@ from lock file"). Stay on npm 10 until that
# override is replaced.
RUN npm install -g npm@10 --no-audit --fund=false

COPY package.json package-lock.json ./
# Cache npm's package tarballs across builds. This survives layer-cache
# invalidations (e.g. when package-lock.json changes), so npm ci stays fast
# even when the COPY layer above can't be reused.
RUN --mount=type=cache,target=/root/.npm,sharing=locked \
    npm ci --legacy-peer-deps --prefer-offline --no-audit --fund=false

# ---------- Stage 2: Build the application ----------
FROM node:24-alpine AS builder

WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY . .

ARG NEXT_PUBLIC_COLLAB_URL
ENV NEXT_PUBLIC_COLLAB_URL=$NEXT_PUBLIC_COLLAB_URL
ARG NEXT_PUBLIC_AUTH0_ENABLED
ENV NEXT_PUBLIC_AUTH0_ENABLED=$NEXT_PUBLIC_AUTH0_ENABLED
# In docker / self-host, rewrites + SSR fetches use the internal hostname
# to reach the backend; the public URL would loop through Caddy back into
# the container. next.config.ts's rewrites() runs at build, so this needs
# to be present at build time.
ARG BACKEND_INTERNAL_URL
ENV BACKEND_INTERNAL_URL=$BACKEND_INTERNAL_URL
# Managed deploys (separate API host) reach the backend via the public URL
# instead of an internal hostname. next.config.ts's rewrites() reads this at
# build time, so it has to be a build arg here, not just a runtime env var.
ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL

ENV NEXT_TELEMETRY_DISABLED=1
# Persist Next.js / Turbopack's incremental build cache across builds.
RUN --mount=type=cache,target=/app/.next/cache,sharing=locked \
    npm run build

# ---------- Stage 3: Production runner ----------
FROM node:24-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Outbound TLS from this image must offer post-quantum key exchange
# (X25519MLKEM768). That needs OpenSSL 3.5 or newer; Node 20 bundled 3.0.
RUN node -e "const [a, b] = process.versions.openssl.split('.').map(Number); if (a < 3 || (a === 3 && b < 5)) { console.error('OpenSSL ' + process.versions.openssl + ' cannot do ML-KEM key exchange'); process.exit(1); }"

# Create non-root user
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copy only what's needed to run
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

# Catch changes to Next's standalone trace before publishing a self-host image.
RUN set -eu; \
    found="$(find /app \( -path '*/node_modules/sharp' -o -path '*/@img/sharp-*' \
        -o -name 'libvips*.so*' -o -name 'sharp*.wasm' \) -print -quit)"; \
    if [ -n "$found" ]; then \
        echo "Unexpected image optimizer in runner: $found" >&2; \
        exit 1; \
    fi

USER nextjs

EXPOSE 3457

ENV PORT=3457
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
