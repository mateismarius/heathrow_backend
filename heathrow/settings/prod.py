from .base import *  # noqa
import environ

env = environ.Env()

DEBUG = False

SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# ── DigitalOcean Spaces ───────────────────────────────────────────────────────
AWS_ACCESS_KEY_ID = env("DO_SPACES_KEY")
AWS_SECRET_ACCESS_KEY = env("DO_SPACES_SECRET")
AWS_STORAGE_BUCKET_NAME = env("DO_SPACES_BUCKET")
AWS_S3_ENDPOINT_URL = env("DO_SPACES_ENDPOINT")  # e.g. https://fra1.digitaloceanspaces.com
AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}
AWS_DEFAULT_ACL = "private"
AWS_S3_SIGNATURE_VERSION = "s3v4"

DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
MEDIA_URL = f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/media/"
