import logging
import os


class EnvFilter(logging.Filter):
    def filter(self, record):
        record.env = os.environ.get("APP_ENV", "local")
        return True
