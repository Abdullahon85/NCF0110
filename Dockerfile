# NCF in ONE container: Vue site + admin panel + Django REST API (gunicorn) + SQLite.
# Build and push:  deploy/push-image.ps1 (Windows) or deploy/push-image.sh
# Run on the server (nothing else is needed there, see README "Docker"):
#   docker run -d --name ncf --restart unless-stopped -p 80:8000 \
#     -v ncf-data:/data -e ALLOWED_HOSTS=example.uz REGISTRY/ncf:latest
# /data = database, uploaded images, backups and the secret key: always mount a volume there.

# ---- 1. Build the Vue site ----
FROM node:22-bookworm-slim AS front
WORKDIR /front
COPY Front/package.json Front/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY Front/ .
# The API is always on the same domain in this layout: /api
ENV VITE_API_URL=
RUN npm run build

# ---- 2. Django + the built site ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SQLITE_PATH=/data/db.sqlite3 \
    SECRET_KEY_FILE=/data/secret_key \
    MEDIA_ROOT=/data/media \
    FRONTEND_DIR=/app/frontend \
    SERVE_MEDIA=True \
    CACHE_DIR=/app/cache \
    TRUSTED_PROXY_COUNT=auto \
    SECURE_SSL_REDIRECT=False \
    WEB_CONCURRENCY=3

WORKDIR /app

RUN useradd --create-home --uid 1000 app

COPY back/requirements.txt .
RUN pip install -r requirements.txt

COPY back/ .
COPY --from=front /front/dist /app/frontend

# - collectstatic: CSS/JS of the Django admin (WhiteNoise). DEBUG=True only for this
#   build step, so settings load without production secrets.
# - whitenoise.compress: pre-gzipped copies of the site files.
# - chmod: readable for the "app" user whatever the file rights on the build machine are.
# - sed: the entrypoint must have Unix line endings even if checked out on Windows.
RUN DEBUG=True python manage.py collectstatic --noinput \
    && python -m whitenoise.compress /app/frontend \
    && sed -i 's/\r$//' /app/docker-entrypoint.sh \
    && chmod -R a+rX /app \
    && chmod a+x /app/docker-entrypoint.sh \
    && mkdir -p /data/media /app/cache \
    && chown -R app:app /data /app/cache

USER app

# No VOLUME instruction on purpose: it would silently create an anonymous volume that is
# lost on update. The entrypoint refuses to start without an explicit -v ...:/data.
EXPOSE 8000

HEALTHCHECK --interval=60s --timeout=10s --start-period=60s --retries=3 \
    CMD ["python", "healthcheck.py"]

ENTRYPOINT ["/app/docker-entrypoint.sh"]
# gevent workers: there may be no web server in front, and ordinary workers would be blocked
# by visitors with a slow or broken connection.
# Worker count: WEB_CONCURRENCY (gunicorn reads it itself).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--worker-class", "gevent", \
     "--worker-tmp-dir", "/dev/shm", "--timeout", "60", "--access-logfile", "-", \
     "--access-logformat", "%(h)s fwd=%({x-forwarded-for}i)s %(t)s \"%(r)s\" %(s)s %(b)s \"%(a)s\""]
