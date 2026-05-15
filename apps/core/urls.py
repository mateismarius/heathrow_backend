from django.urls import path, include

urlpatterns = [
    path("api/", include("apps.schedule.urls"))
]
