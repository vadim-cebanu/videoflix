"""Signal handlers that trigger HLS encoding and clean up files for a movie."""

import os
import shutil

import django_rq
from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_save, post_delete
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


@receiver(post_delete, sender=Movie)
def delete_movie_files(sender, instance, **kwargs):
    """Remove the source upload, thumbnail, and encoded HLS output for a deleted movie."""
    if instance.source_file:
        instance.source_file.delete(save=False)
    if instance.thumbnail:
        instance.thumbnail.delete(save=False)

    hls_dir = os.path.join(settings.MEDIA_ROOT, "videos", str(instance.pk))
    shutil.rmtree(hls_dir, ignore_errors=True)
