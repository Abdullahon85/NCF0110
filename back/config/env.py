"""Helpers for reading configuration from environment variables.

Pure functions: they take the environment mapping explicitly so they can be
unit-tested without touching os.environ or Django settings.
"""

import os
import re
from collections.abc import Mapping
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

# Keys that were ever committed to the repository. Never accept them.
LEAKED_SECRET_KEYS = frozenset(
    {
        "django-insecure-zo(g8-19uk$1amqpb5obk!@=)fdt-=mv7n3voxe-#zhz#k!0x(",
    }
)

MIN_SECRET_KEY_LENGTH = 50

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


def env_bool(name: str, default: bool, environ: Mapping[str, str] = os.environ) -> bool:
    if name not in environ:
        return default
    value = environ[name].strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise ImproperlyConfigured(f"{name} must be a boolean (true/false), got {environ[name]!r}")


def env_list(name: str, default: list[str], environ: Mapping[str, str] = os.environ) -> list[str]:
    if name not in environ:
        return list(default)
    return [item.strip() for item in environ[name].split(",") if item.strip()]


def resolve_secret_key(environ: Mapping[str, str], debug: bool) -> str:
    """SECRET_KEY, or else the contents of SECRET_KEY_FILE (in Docker the container
    generates /data/secret_key on the first start and keeps it on the volume)."""
    key = environ.get("SECRET_KEY", "")
    key_file = environ.get("SECRET_KEY_FILE", "").strip()
    if not key and key_file and Path(key_file).is_file():
        key = Path(key_file).read_text(encoding="utf-8").strip()
    if key in LEAKED_SECRET_KEYS:
        raise ImproperlyConfigured(
            "SECRET_KEY is a leaked key from the repository; generate a new one."
        )
    if not key:
        if debug:
            # Random per process: nothing committed to the repo can sign tokens.
            # Local dev logins reset when the dev server restarts.
            return get_random_secret_key()
        raise ImproperlyConfigured("SECRET_KEY environment variable is required when DEBUG is off.")
    if not debug and (key.startswith("django-insecure") or len(key) < MIN_SECRET_KEY_LENGTH):
        raise ImproperlyConfigured(
            f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} characters and not 'django-insecure' in production."
        )
    return key


DEV_HOSTS = ["localhost", "127.0.0.1"]
DEV_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]  # Vite dev server


def build_allowed_hosts(environ: Mapping[str, str], debug: bool) -> list[str]:
    """ALLOWED_HOSTS (comma-separated) from the environment; localhost added in debug.
    Production must list its domains explicitly; '*' is refused (disables Host validation)."""
    hosts = env_list("ALLOWED_HOSTS", [], environ)
    if debug:
        hosts += DEV_HOSTS
    if "*" in hosts:
        raise ImproperlyConfigured("ALLOWED_HOSTS must list real host names; '*' is not allowed.")
    if not hosts:
        raise ImproperlyConfigured(
            "ALLOWED_HOSTS is required when DEBUG is off (e.g. ALLOWED_HOSTS=shop.uz,www.shop.uz)."
        )
    return list(dict.fromkeys(hosts))


_ORIGIN_RE = re.compile(r"https?://[^/\s*]+")


def build_cors_origins(environ: Mapping[str, str], debug: bool) -> list[str]:
    """Frontend origins allowed to call the API from the browser (CORS + CSRF trusted origins).
    CORS_ALLOWED_ORIGINS is comma-separated, each 'scheme://host[:port]' without a path."""
    origins = env_list("CORS_ALLOWED_ORIGINS", [], environ)
    for origin in origins:
        if not _ORIGIN_RE.fullmatch(origin):
            raise ImproperlyConfigured(
                f"CORS_ALLOWED_ORIGINS entry {origin!r} must look like https://shop.uz (no path, no '*')."
            )
    if debug:
        origins += DEV_CORS_ORIGINS
    return list(dict.fromkeys(origins))


def trusted_proxy_count(environ: Mapping[str, str]) -> int | str:
    """How many proxies in front append to X-Forwarded-For, or "auto" (Docker image default):
    the header is believed only when the connection comes from a private address."""
    value = environ.get("TRUSTED_PROXY_COUNT", "").strip().lower() or "1"
    if value == "auto":
        return value
    try:
        return int(value)
    except ValueError:
        raise ImproperlyConfigured(
            f"TRUSTED_PROXY_COUNT must be a number or 'auto', got {value!r}"
        ) from None


def database_config(environ: Mapping[str, str], base_dir: Path) -> dict:
    """DATABASES['default']. The project uses SQLite only (one file, no database server).

    SQLITE_PATH: path to the database file. Empty -> <base_dir>/db.sqlite3 (local development).
    In Docker it is /data/db.sqlite3 on the persistent "ncf-data" volume.

    WAL journal + IMMEDIATE transactions + busy timeout: several gunicorn workers can
    read and write at the same time without "database is locked" errors.
    """
    if environ.get("DATABASE_URL", "").strip():
        raise ImproperlyConfigured(
            "DATABASE_URL is no longer used: the project runs on SQLite only. "
            "Remove DATABASE_URL; set SQLITE_PATH if the database file must live elsewhere."
        )
    path = environ.get("SQLITE_PATH", "").strip()
    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(path) if path else base_dir / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
        },
    }


def media_root(environ: Mapping[str, str], base_dir: Path) -> str:
    """Folder for uploaded images. Empty MEDIA_ROOT -> <base_dir>/media.
    In Docker it is /data/media on the same volume as the database."""
    return environ.get("MEDIA_ROOT", "").strip() or str(base_dir / "media")


def frontend_dir(environ: Mapping[str, str]) -> str:
    """Folder with the built Vue site (Front/dist). Set in the Docker image, where Django
    serves the site, the admin panel and the API from one process. Empty (local
    development) = the site runs on the Vite dev server instead."""
    return environ.get("FRONTEND_DIR", "").strip()


def cache_dir(environ: Mapping[str, str]) -> str:
    """Directory of the file-based caches (rate-limit counters). Empty CACHE_DIR
    (e.g. copied from .env.example) falls back to the system temp dir."""
    import tempfile

    return environ.get("CACHE_DIR", "").strip() or os.path.join(
        tempfile.gettempdir(), "ncf_django_cache"
    )


def media_url(environ: Mapping[str, str]) -> str:
    """MEDIA_URL: '/media/' when the frontend and API share a domain (default);
    an absolute URL (https://api.example.uz/media/) when the API is on its own
    domain, so image URLs in API responses work from the frontend's domain too."""
    value = environ.get("MEDIA_URL", "").strip() or "/media/"
    if not (value.startswith("/") or _ORIGIN_RE.match(value)):
        raise ImproperlyConfigured(
            "MEDIA_URL must be '/media/' or an absolute http(s) URL ending with /media/."
        )
    return value if value.endswith("/") else value + "/"
