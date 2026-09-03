"""Serializer and view for listing available movies."""

from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from ..models import Movie


class MovieListSerializer(serializers.ModelSerializer):
    """Serialize a movie's public listing fields, including an absolute thumbnail URL."""

    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Movie
        fields = ["id", "created_at", "title", "description", "thumbnail_url", "category"]

    def get_thumbnail_url(self, obj):
        """Build the absolute URL for the movie's thumbnail image."""
        request = self.context.get("request")
        return request.build_absolute_uri(obj.thumbnail.url)


class MovieListView(generics.ListAPIView):
    """List all movies, newest first."""

    queryset = Movie.objects.all().order_by("-created_at")
    serializer_class = MovieListSerializer
    permission_classes = [IsAuthenticated]
