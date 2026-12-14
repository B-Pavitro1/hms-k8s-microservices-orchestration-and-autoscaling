import os

from .base import *  # noqa: F401,F403

DEBUG = True
APP_ENV = "local"
LOCAL_DATA_MODE = True
CELERY_TASK_ALWAYS_EAGER = True

# Local-only fallback; never used by Dockerfile/production settings modules.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "local-dev-only-secret-key-minimum-32-bytes")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
