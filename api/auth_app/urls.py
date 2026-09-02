

from django.contrib import admin
from django.urls import path
from .views import (
    RegistrationView,
    ActivateAccountView,
    CookieTokenObtainPairView,
    CookieTokenRefreshView,
    LogoutView,
    PasswordResetView,
    PasswordConfirmView,
)
from video_app.views import HLSManifestView, HLSSegmentView
from video_app.serializers import MovieListView

urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("activate/<uidb64>/<token>/", ActivateAccountView.as_view(), name="activate"),
    path("login/", CookieTokenObtainPairView.as_view(), name="login"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="token_refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password_reset/", PasswordResetView.as_view(), name="password_reset"),
    path(
        "password_confirm/<uidb64>/<token>/",
        PasswordConfirmView.as_view(),
        name="password_confirm",
    ),
    path("video/", MovieListView.as_view()),
    path("video/<int:movie_id>/<str:resolution>/index.m3u8", HLSManifestView.as_view()),
    path("video/<int:movie_id>/<str:resolution>/<str:segment>/", HLSSegmentView.as_view()),
]
