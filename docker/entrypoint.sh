#!/usr/bin/env sh
set -e
echo "Running migrations..."
python manage.py migrate --noinput
if [ "$DJANGO_COLLECTSTATIC" = "1" ]; then
  echo "Collecting static..."
  python manage.py collectstatic --noinput
fi
exec "$@"
