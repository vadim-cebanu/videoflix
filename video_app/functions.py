"""Background job that transcodes an uploaded movie into HLS renditions via ffmpeg."""

import subprocess
import os
import django_rq
from django.conf import settings
from .models import Movie

RESOLUTIONS = {"480p": 480, "720p": 720, "1080p": 1080}


def encode_resolution(source_path: str, output_dir: str, height: int) -> None:
    """Transcode `source_path` into an HLS playlist at `height` under `output_dir`."""
    os.makedirs(output_dir, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            source_path,
            "-vf",
            f"scale=-2:{height}",
            "-c:v",
            "h264",
            "-c:a",
            "aac",
            "-hls_time",
            "6",
            "-hls_playlist_type",
            "vod",
            "-hls_segment_filename",
            f"{output_dir}/%03d.ts",
            f"{output_dir}/index.m3u8",
        ],
        check=True,
    )


def encode_movie_to_hls(movie_id: int) -> None:
    """Encode the movie's source file into every resolution, updating its status."""
    movie = Movie.objects.get(pk=movie_id)
    movie.status = "processing"
    movie.save()
    base_dir = os.path.join(settings.MEDIA_ROOT, "videos", str(movie_id))
    try:
        for name, height in RESOLUTIONS.items():
            encode_resolution(movie.source_file.path, os.path.join(base_dir, name), height)
        movie.status = "ready"
        movie.save()
    except subprocess.CalledProcessError:
        movie.status = "failed"
        movie.save()
