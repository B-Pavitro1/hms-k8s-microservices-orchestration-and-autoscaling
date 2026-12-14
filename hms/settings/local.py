from .base import *  # noqa: F401,F403

DEBUG = True
APP_ENV = "local"
LOCAL_DATA_MODE = True
CELERY_TASK_ALWAYS_EAGER = True

ALLOWED_HOSTS = ["*"]
