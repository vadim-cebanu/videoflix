from django.apps import AppConfig


class VideoAppConfig(AppConfig):
    """App configuration for video_app."""

    name = "video_app"

    def ready(self):
        """Import signal handlers so they get registered on app startup."""
        from . import signals  # noqa: F401
