#!/bin/bash
# docker/entrypoint.sh
# Runs DB migrations and any startup tasks, then exec's the main command.
set -e

echo "──────────────────────────────────────────"
echo "  Verse News – container startup"
echo "──────────────────────────────────────────"

# Wait for Postgres to be ready (simple TCP check)
echo "[startup] Waiting for database at ${DB_HOST}:${DB_PORT}..."
until pg_isready -h "${DB_HOST:-db}" -p "${DB_PORT:-5432}" -U "${DB_USER:-versenews_user}" -q; do
  echo "[startup] Database not ready yet – retrying in 2s..."
  sleep 2
done
echo "[startup] Database is ready."

# Apply migrations
echo "[startup] Running migrations..."
python manage.py migrate --noinput

# Create superuser from env vars if provided and doesn't exist
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  echo "[startup] Ensuring superuser exists..."
  python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='${DJANGO_SUPERUSER_USERNAME}').exists():
    User.objects.create_superuser(
        username='${DJANGO_SUPERUSER_USERNAME}',
        email='${DJANGO_SUPERUSER_EMAIL:-admin@versenews.com}',
        password='${DJANGO_SUPERUSER_PASSWORD}',
        role='admin',
    )
    print('Superuser created.')
else:
    print('Superuser already exists.')
" 2>/dev/null || true
fi

echo "[startup] Starting: $@"
exec "$@"
