"""Shared Django settings for Medeepovi HMS microservices."""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# SECRET_KEY must come from the environment in every non-local settings module.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

APP_ENV = os.environ.get("APP_ENV", "local")
DJANGO_SERVICE = os.environ.get("DJANGO_SERVICE", "portal")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "corsheaders",
    "apps.common",
    "apps.patients",
    "apps.doctors",
    "apps.appointments",
    "apps.billing",
    "apps.notifications",
    "apps.pharmacy",
    "apps.lab",
    "apps.hr",
    "apps.gateway",
    "apps.dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.common.middleware.SecFetchSiteMiddleware",
    "apps.common.middleware.RequestMetricsMiddleware",
]

ROOT_URLCONF = {
    "portal": "hms.urls",
    "gateway": "hms.urls_gateway",
    "patient": "hms.urls_patient",
    "doctor": "hms.urls_doctor",
    "appointment": "hms.urls_appointment",
    "billing": "hms.urls_billing",
    "notification": "hms.urls_notification",
    "pharmacy": "hms.urls_pharmacy",
    "lab": "hms.urls_lab",
    "hr": "hms.urls_hr",
}.get(DJANGO_SERVICE, "hms.urls")

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.dashboard.context_processors.app_context",
            ],
        },
    },
]

WSGI_APPLICATION = "hms.wsgi.application"


def _build_database_config() -> dict:
    db_url = os.environ.get("DATABASE_URL", "").strip()
    if db_url.startswith("mysql"):
        parsed = urlparse(db_url)
        return {
            "ENGINE": "apps.common.db.mysql_compat",
            "NAME": unquote(parsed.path.lstrip("/")),
            "USER": unquote(parsed.username or "root"),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "127.0.0.1",
            "PORT": str(parsed.port or 3306),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }

    mysql_db = os.environ.get("MYSQL_DATABASE", "").strip()
    if mysql_db:
        return {
            "ENGINE": "apps.common.db.mysql_compat",
            "NAME": mysql_db,
            "USER": os.environ.get("MYSQL_USER", "root"),
            "PASSWORD": os.environ.get("MYSQL_PASSWORD", ""),
            "HOST": os.environ.get("MYSQL_HOST", "127.0.0.1"),
            "PORT": os.environ.get("MYSQL_PORT", "3306"),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }

    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }


DATABASES = {"default": _build_database_config()}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

JWT_ISSUER = os.environ.get("OIDC_ISSUER", "medeepovi-hms")
JWT_AUDIENCE = os.environ.get("OIDC_AUDIENCE", "hms-services")

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.common.permissions.HMSJWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "apps.common.permissions.IsHMSAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

# Never open CORS globally; list origins explicitly when needed.
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
    if o.strip()
]

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "CSRF_TRUSTED_ORIGINS",
        "http://127.0.0.1:8047,http://localhost:8047,http://127.0.0.1:8088,http://localhost:8088",
    ).split(",")
    if o.strip()
]

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", REDIS_URL)
CELERY_TASK_ALWAYS_EAGER = os.environ.get("CELERY_TASK_ALWAYS_EAGER", "true").lower() in {
    "1",
    "true",
    "yes",
}

SERVICE_URLS = {
    "patient": os.environ.get("PATIENT_SERVICE_URL", "http://patient-service:8000"),
    "doctor": os.environ.get("DOCTOR_SERVICE_URL", "http://doctor-service:8000"),
    "appointment": os.environ.get("APPOINTMENT_SERVICE_URL", "http://appointment-service:8000"),
    "billing": os.environ.get("BILLING_SERVICE_URL", "http://billing-service:8000"),
    "notification": os.environ.get("NOTIFICATION_SERVICE_URL", "http://notification-service:8000"),
    "pharmacy": os.environ.get("PHARMACY_SERVICE_URL", "http://pharmacy-service:8000"),
    "lab": os.environ.get("LAB_SERVICE_URL", "http://lab-service:8000"),
    "hr": os.environ.get("HR_SERVICE_URL", "http://hr-service:8000"),
    "gateway": os.environ.get("GATEWAY_URL", "http://api-gateway:8000"),
}

# When true, portal reads/writes the local Django DB instead of calling remote services.
LOCAL_DATA_MODE = os.environ.get("LOCAL_DATA_MODE", "true").lower() in {"1", "true", "yes"}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "structured": {
            "format": "%(asctime)s level=%(levelname)s service=%(name)s env=%(env)s %(message)s",
        }
    },
    "filters": {
        "env_filter": {
            "()": "apps.common.logging.EnvFilter",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "structured",
            "filters": ["env_filter"],
        }
    },
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
