from .base import *  # noqa

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Use local filesystem for media in dev
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# Relaxed security for local dev
CORS_ALLOW_ALL_ORIGINS = True
