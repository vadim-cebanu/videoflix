from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.auth_app.urls")),
    path("django-rq/", include("django_rq.urls")),
]