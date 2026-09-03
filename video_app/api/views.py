"""Views serving HLS manifests and segments for encoded movies."""

import os
from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..models import Movie

ALLOWED_RESOLUTIONS = {"480p", "720p", "1080p"}


class HLSManifestView(APIView):
    """Serve the HLS playlist (.m3u8) for a movie at a given resolution."""

    permission_classes = [IsAuthenticated]

    def get(self, request, movie_id, resolution):
        """Return the manifest file, or the movie's processing status if not ready."""
        if resolution not in ALLOWED_RESOLUTIONS:
            raise Http404("Unknown resolution.")
        movie = Movie.objects.filter(pk=movie_id).first()
        if movie is None or movie.status != "ready":
            return Response({"status": movie.status if movie else "unknown"}, status=202)

        path = os.path.join(settings.MEDIA_ROOT, "videos", str(movie_id), resolution, "index.m3u8")
        if not os.path.exists(path):
            raise Http404("Manifest not found")
        return FileResponse(open(path, "rb"), content_type="application/vnd.apple.mpegurl")


class HLSSegmentView(APIView):
    """Serve an individual HLS video segment (.ts) for a movie."""

    permission_classes = [IsAuthenticated]

    def get(self, request, movie_id, resolution, segment):
        """Return the requested segment file, guarding against path traversal."""
        if resolution not in ALLOWED_RESOLUTIONS:
            raise Http404("Unknown resolution.")
        if "/" in segment or ".." in segment:
            raise Http404("Invalid segment name.")
        path = os.path.join(settings.MEDIA_ROOT, "videos", str(movie_id), resolution, segment)
        if not os.path.exists(path):
            raise Http404("Segment not found.")
        return FileResponse(open(path, "rb"), content_type="video/MP2T")
