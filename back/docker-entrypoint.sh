#!/bin/sh
# Everything the site needs on the server happens here, on every container start.
# Nobody has to run commands by hand: docker run / docker restart is enough.
set -e

# "docker run IMAGE python manage.py ..." and the like: just run the command.
[ "$1" = "gunicorn" ] || exec "$@"

DATA=/data

# 1. The database and the images live in /data. Without a volume they would vanish
#    together with the container on the next update, so refuse to start.
if ! mountpoint -q "$DATA"; then
    echo "ERROR: no volume on $DATA. Add to docker run:  -v ncf-data:$DATA" >&2
    exit 1
fi
if ! [ -w "$DATA" ]; then
    echo "ERROR: $DATA is not writable. For a server folder run:  chown -R 1000:1000 <folder>" >&2
    exit 1
fi
mkdir -p "$MEDIA_ROOT"

# 2. Secret key: generated once and kept on the volume (unless SECRET_KEY is given).
if [ -z "$SECRET_KEY" ] && ! [ -s "$SECRET_KEY_FILE" ]; then
    (umask 077 && python -c "import secrets; print(secrets.token_urlsafe(50))" > "$SECRET_KEY_FILE")
fi

# 3. Database: if the new version changes it, keep a copy first, then migrate.
if [ -s "$SQLITE_PATH" ] && ! python manage.py migrate --check > /dev/null 2>&1; then
    python manage.py backup_db --unless-newer-than 1
fi
python manage.py migrate --noinput

# 4. First administrator (only when there is none).
python manage.py ensure_admin

# 5. Daily database copy and token cleanup, instead of cron on the server.
(
    while :; do
        python manage.py maintenance || echo "maintenance failed, next try in an hour" >&2
        sleep 3600
    done
) &

exec "$@"
