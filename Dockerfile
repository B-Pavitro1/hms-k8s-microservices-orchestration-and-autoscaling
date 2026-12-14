FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=hms.settings.production \
    DJANGO_SERVICE=portal \
    DJANGO_DEBUG=false \
    PORT=8000

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl gcc default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# collectstatic needs a throwaway key at image build time only
RUN chmod +x /app/scripts/entrypoint.sh \
    && DJANGO_SECRET_KEY=build-time-collectstatic-only \
       DJANGO_ALLOWED_HOSTS=localhost \
       python manage.py collectstatic --noinput

EXPOSE 8000

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
CMD ["gunicorn", "hms.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60"]
