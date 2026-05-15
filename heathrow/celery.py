import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "heathrow.settings.prod")

app = Celery("heathrow")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
