# Videoflix Backend

Django REST Framework backend for Videoflix, a video streaming platform. It handles user
registration/authentication (JWT via HTTP-only cookies), email confirmation and password
reset, and video management with automatic transcoding to HLS (adaptive streaming) using
ffmpeg, processed asynchronously via a Redis-backed job queue (django-rq).

## Table of contents

- [Tech stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Getting started](#getting-started)
  - [1. Clone the repository](#1-clone-the-repository)
  - [2. Configure environment variables](#2-configure-environment-variables)
  - [3. Build and start the containers](#3-build-and-start-the-containers)
  - [4. Access the application](#4-access-the-application)
- [How video processing works](#how-video-processing-works)
- [Main API endpoints](#main-api-endpoints)
- [Useful commands](#useful-commands)
- [Troubleshooting](#troubleshooting)

## Tech stack

- Python 3.12 / Django 6.1 / Django REST Framework
- PostgreSQL (database)
- Redis + django-rq (background jobs / task queue)
- ffmpeg (video transcoding to HLS)
- SimpleJWT (authentication via cookies)
- Docker & Docker Compose

## Prerequisites

- Docker and Docker Compose installed

That's it — the application, database, cache/queue, and worker all run in containers, so
no local Python, PostgreSQL, Redis, or ffmpeg installation is required. The project is
designed to be started entirely through Docker Compose; the `docker-compose.yml` and
`backend.Dockerfile` files should not be modified.

## Getting started

### 1. Clone the repository

```bash
git clone <repository-url>
cd videoflix
```

### 2. Configure environment variables

Copy the provided template and adjust the values as needed:

```bash
cp .env.template .env
```

Open `.env` and review/update the variables:

| Variable | Description |
|---|---|
| `DJANGO_SUPERUSER_USERNAME` / `DJANGO_SUPERUSER_PASSWORD` / `DJANGO_SUPERUSER_EMAIL` | Credentials for the admin account created automatically on startup |
| `SECRET_KEY` | Django secret key — see [below](#generating-a-secret_key) for how to generate one |
| `DEBUG` | `True` for local development, `False` in production |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated list of trusted origins for CSRF |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | PostgreSQL connection settings (`DB_HOST` should stay `db` when using Docker Compose) |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` / `REDIS_LOCATION` | Redis connection settings (`REDIS_HOST` should stay `redis` when using Docker Compose) |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` / `EMAIL_USE_TLS` / `EMAIL_USE_SSL` / `DEFAULT_FROM_EMAIL` | SMTP settings used for account activation and password reset emails |
| `FRONTEND_URL` | Base URL of the frontend app, used to build activation/password-reset links |
| `CORS_ALLOWED_ORIGINS` | Comma-separated list of origins allowed to call the API |
| `SUPPORT_EMAIL` | Support contact email shown in outgoing emails (optional, has a default) |

#### Generating a `SECRET_KEY`

The value in `.env.template` is just a placeholder for local development. For any
deployment beyond your own machine, generate a unique key instead of reusing it.

With Python installed locally:

```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

If you don't have Django installed locally yet, any long random string works too, e.g.:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the generated value into `.env` as `SECRET_KEY=...` (keep it quoted if it contains
special characters like `$` or `"`).

### 3. Build and start the containers

```bash
docker compose up --build
```

This starts four services:

- **db** — PostgreSQL database
- **redis** — Redis (cache + job queue backend)
- **web** — Django app (runs migrations, creates the superuser, starts an in-process
  `rqworker`, and serves the app with Gunicorn on port `8000`)
- **worker** — a dedicated `rqworker` process that transcodes uploaded videos to HLS
  in the background

On first startup the `web` service automatically:

1. Waits for PostgreSQL to become available
2. Runs `collectstatic`, `makemigrations`, and `migrate`
3. Creates a Django superuser from the `DJANGO_SUPERUSER_*` environment variables
   (skipped if that user already exists)
4. Starts serving the app

### 4. Access the application

- API: [http://localhost:8000/api/](http://localhost:8000/api/)
- Django admin: [http://localhost:8000/admin/](http://localhost:8000/admin/)
- RQ dashboard: [http://localhost:8000/django-rq/](http://localhost:8000/django-rq/)

Log in to the admin panel with the `DJANGO_SUPERUSER_*` credentials from your `.env` file.

## How video processing works

1. A video (`Movie`) is created — typically via the Django admin — with a title,
   description, category, thumbnail, and source video file.
2. Saving a new `Movie` enqueues a background job on the Redis queue.
3. The `worker` service picks up the job and uses ffmpeg to transcode the source video
   into HLS renditions at 480p, 720p, and 1080p, storing the manifests and segments
   under `media/videos/<movie_id>/<resolution>/`.
4. The movie's `status` field tracks progress: `pending` → `processing` → `ready`
   (or `failed` if transcoding errors out).
5. Once `ready`, the video is streamable via the HLS endpoints below.

## Main API endpoints

All endpoints are prefixed with `/api/`.

| Method | Endpoint | Description |
|---|---|---|
| POST | `register/` | Register a new user |
| GET | `activate/<uidb64>/<token>/` | Activate an account from the confirmation email |
| POST | `login/` | Log in and receive JWT cookies |
| POST | `token/refresh/` | Refresh the access token |
| POST | `logout/` | Log out and clear auth cookies |
| POST | `password_reset/` | Request a password reset email |
| POST | `password_confirm/<uidb64>/<token>/` | Confirm a new password |
| GET | `video/` | List available videos |
| GET | `video/<movie_id>/<resolution>/index.m3u8` | HLS manifest for a video/resolution |
| GET | `video/<movie_id>/<resolution>/<segment>/` | HLS video segment |

Video endpoints require authentication. Supported resolutions: `480p`, `720p`, `1080p`.

## Useful commands

Run any `manage.py` command inside the running `web` container, for example:

```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
```

View logs:

```bash
docker compose logs -f web
docker compose logs -f worker
```

Stop the stack:

```bash
docker compose down
```

Stop the stack and remove volumes (database, Redis, media, and static data):

```bash
docker compose down -v
```

## Troubleshooting

### `NotADirectoryError` during `collectstatic` (Docker)

If the `web` container crashes on startup with a traceback ending in something like:

```
NotADirectoryError: [Errno 20] Not a directory: '/app/staticfiles/admin/css'
```

this is not a code issue — it happens when the project directory lives on an NTFS/exFAT
partition mounted through FUSE (e.g. `fuseblk` on Linux, or a Windows drive shared into
WSL/Docker Desktop). Docker bind-mounts (`.:/app` in `docker-compose.yml`) that write many
small nested files/directories — exactly what `collectstatic` does — can corrupt or fail
intermittently on that kind of filesystem.

Fixes, in order of preference:

1. **Move the project to a native Linux filesystem** (e.g. `ext4`) — under your home
   directory instead of an NTFS-formatted drive — and re-run `docker compose up --build`.
2. If you must keep the project on that drive, delete the local `staticfiles/` and
   `static/` folders and retry — the failure is intermittent and a clean retry sometimes
   succeeds:
   ```bash
   rm -rf staticfiles static
   docker compose up --build
   ```
3. Alternatively, run Docker Desktop's VM/WSL2 backend instead of a native Linux Docker
   engine bind-mounting the NTFS path directly — this avoids the FUSE bind-mount path
   entirely. Do not modify the provided `docker-compose.yml`/`Dockerfile` to work around
   this; it's an environment issue, not a project configuration issue.

This was reproduced and confirmed during testing: a fresh `git clone` on an NTFS
(`fuseblk`) partition consistently failed `collectstatic` inside the container, while the
exact same command succeeded when writing to the container's internal filesystem instead
of the bind-mounted path.
