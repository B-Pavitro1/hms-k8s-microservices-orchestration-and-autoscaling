#!/usr/bin/env sh
set -eu

echo "[entrypoint] service=${DJANGO_SERVICE:-portal} env=${APP_ENV:-local}"

python manage.py migrate --noinput

if [ "${SEED_DEMO:-false}" = "true" ]; then
  python manage.py seed_demo
fi

exec "$@"
