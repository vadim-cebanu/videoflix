"""URL routes for the video_app API."""

from django.urls import path

from .serializers import MovieListView
from .views import HLSManifestView, HLSSegmentView

urlpatterns = [
    path("video/", MovieListView.as_view()),
    path("video/<int:movie_id>/<str:resolution>/index.m3u8", HLSManifestView.as_view()),
    path("video/<int:movie_id>/<str:resolution>/<str:segment>/", HLSSegmentView.as_view()),
]
