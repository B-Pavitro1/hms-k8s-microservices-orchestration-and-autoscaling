import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() in {"1", "true", "yes"}
APP_ENV = "dev"
LOCAL_DATA_MODE = os.environ.get("LOCAL_DATA_MODE", "false").lower() in {"1", "true", "yes"}

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if not SECRET_KEY:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set in the dev environment")

CORS_ALLOW_ALL_ORIGINS = False
