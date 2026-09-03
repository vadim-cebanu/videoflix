"""Models for uploaded movies and their HLS encoding status."""

from django.db import models


class Movie(models.Model):
    """An uploaded movie and the state of its HLS transcoding pipeline."""

    STATUS_CHOISES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("ready", "Ready"),
        ("failed", "Failed"),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)
    thumbnail = models.ImageField(upload_to="thumbnails/")
    source_file = models.FileField(upload_to="uploads/")
    status = models.CharField(max_length=20, choices=STATUS_CHOISES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the movie's title."""
        return self.title
