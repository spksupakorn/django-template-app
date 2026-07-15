# syntax=docker/dockerfile:1
#
# Multi-stage build:
#   builder  -> installs prod deps into a venv
#   runtime  -> non-root app image served by gunicorn (production)
#   dev      -> runtime + dev deps (pytest, ruff, factory-boy) for testing
#
# Build the dev image with:  docker compose build   (override targets dev)
# Build prod-like image:     docker compose -f docker-compose.yml build
# Build runtime explicitly:   docker build --target runtime -f docker/Dockerfile .

ARG PYTHON_VERSION=3.12-slim

FROM python:${PYTHON_VERSION} AS builder
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY requirements/ ./requirements/
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements/prod.txt

FROM python:${PYTHON_VERSION} AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
RUN groupadd -r app && useradd -r -g app app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app . /app
# Windows build contexts do not preserve the executable bit. Also ensure the
# non-root `app` user can create STATIC_ROOT / MEDIA_ROOT at runtime
# (collectstatic + uploads): WORKDIR created /app as root, and COPY --chown
# only chowns the copied files, not the pre-existing /app directory itself.
RUN chmod +x docker/entrypoint.sh \
 && mkdir -p /app/staticfiles /app/media \
 && chown -R app:app /app
USER app
EXPOSE 8000
ENTRYPOINT ["./docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]

# Dev image: adds the dev toolchain on top of runtime.
FROM runtime AS dev
USER root
RUN pip install --no-cache-dir -r requirements/dev.txt
USER app
