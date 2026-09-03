"""Signal handlers that trigger HLS encoding when a movie is created."""

import django_rq
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Movie
from .functions import encode_movie_to_hls


@receiver(post_save, sender=Movie)
def enqueue_hls_encoding(sender, instance, created, **kwargs):
    """Queue HLS encoding for a newly created movie once its transaction commits."""
    if not created:
        return
    transaction.on_commit(
        lambda: django_rq.get_queue("default").enqueue(encode_movie_to_hls, instance.pk)
    )
