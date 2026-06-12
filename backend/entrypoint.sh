#!/bin/bash
set -euo pipefail

echo "Waiting for PostgreSQL..."
until python - <<'PY'
import os
import psycopg2

try:
    psycopg2.connect(
        dbname=os.environ.get('DB_NAME', 'coderswar'),
        user=os.environ.get('DB_USER', 'postgres'),
        password=os.environ.get('DB_PASSWORD', ''),
        host=os.environ.get('DB_HOST', 'db'),
        port=os.environ.get('DB_PORT', '5432'),
    ).close()
except Exception:
    raise SystemExit(1)
PY
do
    echo "PostgreSQL is not ready yet; waiting 2 seconds..."
    sleep 2
done
echo "PostgreSQL is ready."

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting Daphne ASGI server..."
exec daphne -b 0.0.0.0 -p 8000 config.asgi:application
