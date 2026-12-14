from .base import *  # noqa: F401,F403

DEBUG = True
APP_ENV = "dev"
LOCAL_DATA_MODE = os.environ.get("LOCAL_DATA_MODE", "false").lower() in {"1", "true", "yes"}  # noqa: F405

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
