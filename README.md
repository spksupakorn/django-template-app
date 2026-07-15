# Django Scaffold — Reusable MVT + API Template

A reusable Django 5.2 template repo that boots every new project from the same
foundation: a REST **API** (DRF) and an **HTML** layer, CRUD, validation, a
single central **response envelope**, JWT auth, RBAC, Swagger, PostgreSQL,
production Docker, and Cloud Run / Cloud SQL / GCS readiness.

Copy this directory, rename, and start building domain apps.

---

## Table of Contents

- [Django Scaffold — Reusable MVT + API Template](#django-scaffold--reusable-mvt--api-template)
  - [Table of Contents](#table-of-contents)
  - [Tech Stack](#tech-stack)
  - [Project Structure](#project-structure)
  - [Architecture](#architecture)
  - [The Response Envelope](#the-response-envelope)
  - [Errors \& `AppError`](#errors--apperror)
  - [Authentication (JWT)](#authentication-jwt)
  - [Authorization (RBAC)](#authorization-rbac)
  - [Validation](#validation)
  - [Settings \& Environment](#settings--environment)
  - [Database](#database)
  - [Static \& Media Storage](#static--media-storage)
  - [Swagger / OpenAPI](#swagger--openapi)
  - [HTML Layer](#html-layer)
  - [Running Locally (Docker)](#running-locally-docker)
  - [Testing \& Linting](#testing--linting)
  - [Production Docker](#production-docker)
  - [Cloud Run / Cloud SQL / GCS](#cloud-run--cloud-sql--gcs)
  - [Reuse Workflow (start a new project)](#reuse-workflow-start-a-new-project)
  - [Adding a New Domain App](#adding-a-new-domain-app)
  - [Gotchas \& Non-Obvious Details](#gotchas--non-obvious-details)

---

## Tech Stack

Python 3.12 · Django 5.2 · DRF 3.15 · drf-spectacular · djangorestframework-simplejwt ·
psycopg 3 · django-environ · gunicorn · whitenoise · django-storages +
google-cloud-storage (prod) · ruff · pytest-django · factory-boy · PostgreSQL 16 ·
Docker (multi-stage).

Pinned in `requirements/{base,dev,prod}.txt`.

---

## Project Structure

```
django-scaffold/
├── manage.py                       # DJANGO_SETTINGS_MODULE=config.settings.dev
├── pyproject.toml                  # ruff + pytest-django config
├── conftest.py                     # root pytest fixtures (user, admin_user)
├── .env.example / .env             # env config (.env is gitignored)
├── requirements/{base,dev,prod}.txt
│
├── config/                         # infrastructure
│   ├── settings/{base,dev,prod}.py # env-driven settings split
│   ├── urls.py                     # root URL wiring
│   ├── asgi.py / wsgi.py
│
├── common/                         # shared building blocks
│   ├── models.py                   # TimestampedModel (abstract)
│   ├── viewsets.py                 # BaseViewSet
│   ├── pagination.py               # DefaultPagination
│   ├── exceptions.py               # AppError + custom_exception_handler
│   ├── renderers.py                # EnvelopeJSONRenderer
│   ├── logging.py                  # structured JSON logging (LOGGING)
│   └── health.py                   # /health/ probe
│
├── apps/
│   ├── accounts/                   # auth + RBAC (User, JWT, permissions)
│   │   ├── models.py managers.py serializers.py api_views.py
│   │   ├── permissions.py admin.py urls.py
│   │   ├── management/commands/seed_groups.py
│   │   └── tests/
│   └── items/                      # sample CRUD domain (the copyable template app)
│       ├── models.py services.py serializers.py
│       ├── api_views.py            # REST (DRF ViewSet)
│       ├── views.py forms.py       # HTML (class-based)
│       ├── urls.py urls_api.py     # HTML routes / API router (split)
│       ├── admin.py
│       └── tests/
│
├── templates/                      # base, home, registration/login, items/*, 4xx/5xx
├── static/css/app.css
└── docker/{Dockerfile,entrypoint.sh}  docker-compose.yml  docker-compose.override.yml
```

---

## Architecture

Three top-level packages with clear responsibilities:

- **`config/`** — infrastructure: settings, root URLs, ASGI/WSGI. No domain logic.
- **`apps/<name>/`** — one Django app per business domain. Each follows a light
  **services layer**:
  - `models.py` — data models.
  - `services.py` — business rules; the only place that raises `AppError`.
  - `serializers.py` — (de)serialization + field validation.
  - `api_views.py` — thin REST views that call services.
  - `views.py` / `forms.py` — HTML layer (optional).
- **`common/`** — cross-cutting building blocks shared by all apps (envelope,
  pagination, exceptions, base model/viewset, logging, health).

Data flow (API): `Request → ItemViewSet → serializer.is_valid() → services.* →
Response → EnvelopeJSONRenderer`.

App labels are dotted modules with short labels: `apps.accounts` → label
`accounts`, `apps.items` → label `items`. `AUTH_USER_MODEL = "accounts.User"`.

---

## The Response Envelope

Every API response has **one shape**, produced by
`common/renderers.py::EnvelopeJSONRenderer`:

**Success** (`2xx`):
```json
{"success": true, "message": "<HTTP reason phrase>", "data": <payload>, "errors": null}
```

**Paginated list** — `data` is the pagination object:
```json
{"success": true, "message": "OK",
 "data": {"page": 1, "size": 20, "count": 0, "total_pages": 1, "results": []},
 "errors": null}
```

**Error** (`4xx`/`5xx`):
```json
{"success": false, "message": "<human message>", "data": null,
 "errors": {"<field>": ["..."]} | {"detail": ["..."]}}
```

`DefaultPagination` (`common/pagination.py`) controls list shape: query params
`?page=` and `?size=` (max 100), default page size 20.

> **204 No Content** responses render an empty body (per HTTP spec).

---

## Errors & `AppError`

`common/exceptions.py` provides:

- **`AppError(message, errors=None, status=422)`** — raise from **services** for
  business-rule violations. Example:
  ```python
  raise AppError("Item not found.", status=404)
  ```
- **`custom_exception_handler(exc, context)`** — DRF's `EXCEPTION_HANDLER`. It
  normalizes every exception into `{"message", "errors"}`; the renderer wraps
  that into the error envelope.

Normalization rules:
- DRF `ValidationError` (dict) → `errors = {field: [msgs]}`, `message = "Invalid input."`
- DRF `ValidationError` (list) → `errors = {"non_field_errors": [...]}`.
- Other `APIException` (string detail) → `errors = {"detail": [message]}`.
- `AppError` → its own `message`/`errors`/`status`.
- Truly unhandled exceptions → `500` with `"Internal server error."` (and logged).

**Auth status:** missing/invalid credentials return **401** (the handler forces
`NotAuthenticated`/`AuthenticationFailed` to 401; DRF defaults to 403 when the
authenticator exposes no `WWW-Authenticate` header).

---

## Authentication (JWT)

Mounted at `/api/auth/` (`apps/accounts/urls.py`):

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/login` | obtain access + refresh (`{email, password}`) |
| `POST /api/auth/refresh` | refresh access token |
| `POST /api/auth/verify` | verify a token |
| `GET  /api/auth/me` | current user profile (requires auth) |

Send tokens as `Authorization: Bearer <access>`. Lifetimes and signing key are
env-tunable (`JWT_*`). Login uses **email** (the custom `accounts.User` model
sets `USERNAME_FIELD = "email"`).

---

## Authorization (RBAC)

`apps/accounts/permissions.py` exposes two **factory** permission classes:

```python
from apps.accounts.permissions import IsInRole, HasPermission
from rest_framework.permissions import IsAuthenticated

permission_classes = [IsAuthenticated, IsInRole("admin")]
# or require a specific Django perm:
permission_classes = [IsAuthenticated, HasPermission("items.add_item")]
```

Roles are Django `Group`s. Seed the defaults with:

```bash
python manage.py seed_groups
```

This creates **admin** (add/change/delete/view), **editor** (add/change/view),
and **viewer** (view) groups wired to the `items.*` model permissions. Assign a
user to a group to grant the role; `IsInRole("admin")` then admits them.

> The sample `ItemViewSet` is gated only by `IsAuthenticated`. To restrict
> writes to admins, add `get_permissions()` (see the note in `apps/items/api_views.py`).

---

## Validation

Validation happens in two places:

1. **Serializer** (`apps/items/serializers.py`) — e.g. `validate_price()` rejects
   `price <= 0`. Produces `400` with `{field: [msg]}`.
2. **Services** (`apps/items/services.py`) — `_validate_price()` re-checks and
   raises `AppError` (422). The service layer is the authority on business rules.

---

## Settings & Environment

Split settings: `config/settings/base.py` (everything), `dev.py` (DEBUG=True),
`prod.py` (security headers, HSTS, secure cookies).

All config comes from env via **django-environ**. `.env` is gitignored;
`.env.example` documents every variable:

| Variable | Default | Notes |
|---|---|---|
| `SECRET_KEY` | dev key | rotate in prod |
| `DEBUG` | False | True in dev |
| `ALLOWED_HOSTS` | `*` | comma list |
| `DJANGO_SETTINGS_MODULE` | `config.settings.dev` | `…prod` in prod |
| `DATABASE_URL` | local postgres | used unless `USE_CLOUD_SQL` |
| `DB_CONN_MAX_AGE` | 60 | persistent conn seconds |
| `USE_CLOUD_SQL` | False | switch to Unix-socket Cloud SQL |
| `INSTANCE_CONNECTION_NAME` | — | `project:region:instance` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | — | Cloud SQL creds |
| `JWT_SIGNING_KEY` | dev key | use a 32+ char secret |
| `JWT_ACCESS_LIFETIME_MINUTES` | 15 | |
| `JWT_REFRESH_LIFETIME_DAYS` | 7 | |
| `USE_GCS` | False | switch media storage to GCS |
| `GS_BUCKET_NAME` / `GS_PROJECT_ID` | — | GCS config |
| `LOG_LEVEL` | INFO | |
| `CORS_ALLOWED_ORIGINS` | — | comma list (optional) |

---

## Database

PostgreSQL 16. Locally, a `db` service in `docker-compose.yml`. In prod, either
`DATABASE_URL` or the Cloud SQL Unix socket (when `USE_CLOUD_SQL=True`).

`conn_max_age` + `CONN_HEALTH_CHECKS=True` keep connections healthy.

---

## Static & Media Storage

`STORAGES` is env-driven:

- **Local** (`USE_GCS=False`, default): `FileSystemStorage` for media,
  `StaticFilesStorage` for static. Whitenoise serves static in prod.
- **GCS** (`USE_GCS=True`): `django-storages` Google Cloud Storage for media,
  Whitenoise `CompressedManifestStaticFilesStorage` for static, `publicRead` ACL.

---

## Swagger / OpenAPI

drf-spectacular is wired under `/api/`:

| URL | View |
|---|---|
| `/api/schema/` | OpenAPI schema (JSON/YAML) |
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |

Security scheme is `jwtAuth` (Bearer). Schema is `COMPONENT_SPLIT_REQUEST`.

---

## HTML Layer

Session-authenticated (Django auth), for admin-style browsing:

- `LOGIN_URL = "/login/"`, provided by `django.contrib.auth.urls` (included at `/`).
- `templates/base.html` — nav (Home / Items / login or user+logout).
- `templates/home.html`, `templates/registration/login.html`.
- `apps/items/views.py` — `LoginRequiredMixin` class-based CRUD: list / detail /
  create / update / delete, rendered from `templates/items/*.html`.
- Custom `403.html`, `404.html`, `500.html`.

The HTML routes live in `apps/items/urls.py` (mounted at `/`); the API router
lives in `apps/items/urls_api.py` (mounted at `/api/`). They are split to avoid a
URL-name collision — see [Gotchas](#gotchas--non-obvious-details).

---

## Running Locally (Docker)

Requires Docker. `.env` is auto-created from `.env.example` if missing.

```bash
cp .env.example .env           # one-time
docker compose up --build      # dev: runserver + live reload (override auto-merges)
```

- `db` — PostgreSQL 16 (health-checked).
- `web` — dev image (Python 3.12 + dev deps), `runserver 0.0.0.0:8000`, your
  code mounted at `/app` for live reload.

Visit <http://localhost:8000/>.

To run the **production** image (gunicorn, no volume mount) instead:

```bash
docker compose -f docker-compose.yml up --build
```

---

## Testing & Linting

```bash
# full suite (run inside the dev container)
docker compose run --rm --entrypoint pytest web

# one file
docker compose run --rm --entrypoint pytest web apps/items/tests/test_api.py -v

# Django system check
docker compose run --rm --entrypoint python web manage.py check

# lint
docker compose run --rm --entrypoint ruff web check .
```

Tests use **pytest-django** + **factory-boy**. `conftest.py` provides `user` and
`admin_user` fixtures. The suite covers: pagination shape, exception
normalization, RBAC permissions, item services, and the full API envelope
(auth/pagination/validation/404).

Current status: **18 passed**, `manage.py check` clean, `ruff` clean.

---

## Production Docker

`docker/Dockerfile` is multi-stage:

- **`builder`** — builds a venv and installs `requirements/prod.txt`.
- **`runtime`** — non-root `app` user, copies the venv + code, runs
  `entrypoint.sh` then `gunicorn` (3 workers). `STATIC_ROOT`/`MEDIA_ROOT` are
  pre-created and `chown`ed so `collectstatic`/uploads work as non-root.
- **`dev`** — `runtime` + `requirements/dev.txt` (pytest, ruff, factory-boy).

`docker/entrypoint.sh` runs `migrate --noinput`, then `collectstatic` if
`DJANGO_COLLECTSTATIC=1`, then `exec "$@"`.

`docker-compose.yml` (base): `db` + `web` (prod settings, gunicorn,
`DJANGO_COLLECTSTATIC=1`). `docker-compose.override.yml` (auto-merged in dev):
builds the `dev` target, `runserver`, dev settings, mounts `.` at `/app`.

---

## Cloud Run / Cloud SQL / GCS

The same code runs locally and on Cloud Run via env switches:

1. **Build & push** the `runtime` image to Artifact Registry:
   ```bash
   docker build --target runtime -f docker/Dockerfile \
     -t <REGION>-docker.pkg.dev/<PROJECT>/<REPO>/<IMAGE>:<TAG> .
   docker push <REGION>-docker.pkg.dev/<PROJECT>/<REPO>/<IMAGE>:<TAG>
   ```
2. **Deploy** to Cloud Run with:
   - `DJANGO_SETTINGS_MODULE=config.settings.prod`
   - `USE_CLOUD_SQL=True`, `INSTANCE_CONNECTION_NAME=project:region:instance`,
     `DB_NAME/DB_USER/DB_PASSWORD`
   - `USE_GCS=True`, `GS_BUCKET_NAME`, `GS_PROJECT_ID` (and grant the Cloud Run
     service account `roles/storage.objectAdmin` on the bucket)
   - a real `SECRET_KEY` and a 32+ char `JWT_SIGNING_KEY`
   - Cloud SQL socket mounted at `/cloudsql` (the `HOST` is built from
     `INSTANCE_CONNECTION_NAME` automatically)
3. **Health**: Cloud Run probes `/health/` (200 ok / 503 degraded).
4. **Concurrency / instances**: bound total DB connections to stay under
   PostgreSQL's `max_connections` (default 100). With Gunicorn workers `W` and
   Cloud Run `--max-instances N`: keep `W × N` (plus a safety margin) below ~80.
   e.g. 3 workers → `--max-instances 26`. Raise `max_connections` or lower
   `DB_CONN_MAX_AGE` if you need more.
5. **Migrations**: run via the entrypoint on cold start, or as a separate
   Cloud Run Job for control. `seed_groups` similarly as a Job.

---

## Reuse Workflow (start a new project)

1. **Copy** this directory: `cp -r django-scaffold myproject && cd myproject`.
2. **Drop the old git history** (if any) and `git init`.
3. **Rename** the project: update `SPECTACULAR_SETTINGS.TITLE/DESCRIPTION`,
   `.env` (`SECRET_KEY`, `JWT_SIGNING_KEY` → real random values), and the DB name
   in `DATABASE_URL` / `docker-compose.yml`.
4. `cp .env.example .env`, fill in prod secrets when deploying.
5. `docker compose up --build`, then:
   ```bash
   docker compose exec web python manage.py makemigrations
   docker compose exec web python manage.py migrate
   docker compose exec web python manage.py seed_groups
   docker compose exec web python manage.py createsuperuser
   ```
6. Keep `apps/items` as a reference, or delete it and build your own domain apps
   (see below). If you remove `items`, also drop it from
   `config/settings/base.py::INSTALLED_APPS` and the `path("api/", …)` /
   `path("", include("apps.items.urls"))` lines in `config/urls.py`.

---

## Adding a New Domain App

Mirror the `items` app:

1. `python manage.py startapp <name>` under `apps/<name>/`, set `label` in
   `apps.py` and add `apps.<name>` to `INSTALLED_APPS`.
2. Add a model inheriting `common.models.TimestampedModel`.
3. Write `services.py` (business rules, raise `AppError`).
4. Write `serializers.py` (validation) and `api_views.py` (thin ViewSet calling
   services).
5. Register a router in a new `apps/<name>/urls_api.py` and HTML routes in
   `urls.py`; mount both in `config/urls.py`:
   ```python
   path("api/", include(("apps.<name>.urls_api", "<name>"), namespace="api")),
   path("", include("apps.<name>.urls")),
   ```
6. `makemigrations`, write tests under `apps/<name>/tests/`, run the suite.

---

## Gotchas & Non-Obvious Details

These are easy to regress — read before editing the corresponding files.

- **Do NOT import `common.renderers`/`exceptions`/`pagination` objects at the top
  of `config/settings/base.py`.** `REST_FRAMEWORK` references them by dotted-path
  **string** (DRF imports them lazily at request time). Importing the objects
  during settings-module execution pulls in `rest_framework.views`, whose
  `APIView` class body reads `api_settings` and caches an **empty**
  `REST_FRAMEWORK` before it is defined — silently reverting to DRF defaults
  (plain JSONRenderer, default exception handler) for the whole process. The
  current `base.py` deliberately omits those imports.
- **URL-name collision:** the items API router (`basename="item"` → `item-list`)
  and the HTML routes (`name="item-list"`) would collide. They are split into
  `urls_api.py` (mounted under `/api/` with `namespace="api"`) and `urls.py`
  (HTML, mounted at `/`, bare names matching `reverse_lazy`/template tags).
- **`/app` ownership in Docker:** `WORKDIR /app` creates `/app` as root, and
  `COPY --chown=app:app` only chowns copied files. The Dockerfile explicitly
  `mkdir + chown`s `staticfiles`/`media` so non-root `collectstatic`/uploads work.
- **401 vs 403:** unauthenticated requests are forced to **401** in
  `custom_exception_handler` (DRF+simplejwt otherwise returns 403).
- **`ItemViewSet` is a bare `viewsets.ViewSet`** with a manual `paginator`
  property using `DefaultPagination` (not DRF's default), so list responses get
  the `{page,size,count,total_pages,results}` envelope shape.
- **`DJANGO_COLLECTSTATIC=1`** triggers `collectstatic` in the entrypoint
  (set for the prod compose service).
- **`.env` is gitignored** and not baked into the image (`.dockerignore`).
