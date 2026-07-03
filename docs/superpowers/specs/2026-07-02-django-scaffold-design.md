# Reusable Django MVT Scaffold — Design Spec

- **Date:** 2026-07-02
- **Status:** Approved
- **Owner:** ball
- **Location:** `C:\Users\ball\Documents\django-scaffold`

## 1. Overview

A reusable Django project scaffold (a **template repo**) that boots every new
project with the same proven foundations: API-first + HTML layer, CRUD,
validation, centralized response formatting, centralized error handling,
PostgreSQL ORM, JWT authentication, RBAC, Swagger/OpenAPI docs, and a
production-grade Docker setup.

New projects are started by cloning/copying the template and renaming. The
scaffold ships full example apps (`accounts` + a sample CRUD app `items`) so the
patterns are concrete and copyable.

### Goals
- One project, many apps — **each app has one responsibility**.
- Consistent structure every project inherits.
- A copyable example app demonstrating the full pattern end-to-end.
- Central, uniform API response format for success and error.
- Production-grade Docker with no host Python version assumptions.

### Non-goals (out of scope / YAGNI)
- Celery/Redis async workers (stub only — commented out, not wired).
- Front-end SPA framework (HTML layer uses Django templates).
- Social login / OAuth providers.
- Multi-tenancy.
- Kubernetes / advanced deployment manifests.
- CI pipeline (optional add-on; not required for v1).

## 2. Decisions

| # | Topic | Choice |
|---|-------|--------|
| 1 | Reuse mechanism | Template repo (clone → rename) |
| 2 | API style | Both JSON APIs **and** HTML templates |
| 3 | RBAC model | Django built-in `Group`/`Permission` + DRF permission classes |
| 4 | Auth tokens | JWT via `djangorestframework-simplejwt` |
| 5 | Example code | Full example apps (`accounts` + `items`) |
| 6 | Location | `C:\Users\ball\Documents\django-scaffold` |
| 7 | Layout | Modular `apps/` + `config/` + `common/`, with a light services layer |
| 8 | Response format | Central rich envelope (success + error) via custom renderer; custom pagination returns `{ page, size, count, total_pages, results }` (query: `?page=&size=`) |
| 9 | Sample app surfaces | Both API (`/api/items/`) and HTML (`/items/`) for the same data |
| 10 | Container Python | 3.12 (pinned in Docker; host version is irrelevant) |
| 11 | Database | PostgreSQL 16 (Docker dev); Google **Cloud SQL** Postgres in prod |
| 12 | Deployment target | Docker Compose (dev) + Google **Cloud Run** (prod); DB config is env-driven so the same code runs both |
| 13 | File/media storage | Filesystem (dev); **Google Cloud Storage** via django-storages (prod media); Whitenoise serves static (env-driven `USE_GCS`) |

## 3. Tech Stack (pinned)

- Python **3.12**
- Django **5.2.x**
- Django REST Framework **3.15.x**
- `drf-spectacular` (OpenAPI / Swagger)
- `djangorestframework-simplejwt` (JWT)
- `psycopg[binary]` **3.x** (Postgres driver)
- `cloud-sql-python-connector` (prod only — Cloud Run/Cloud SQL auth + pooled connections)
- `django-environ` (env-based config)
- `gunicorn` (prod WSGI server)
- `whitenoise` (prod static-file serving on Cloud Run — no nginx needed)
- `django-storages` + `google-cloud-storage` (prod media on Google Cloud Storage)
- `ruff` (lint + format)
- `pytest-django` + `factory-boy` (tests)
- PostgreSQL **16**

## 4. Architecture & Layout

```
django-scaffold/                         ← template repo (clone → rename)
├── config/                              ← project package (infrastructure)
│   ├── settings/
│   │   ├── __init__.py                  ← selects dev vs prod
│   │   ├── base.py                      ← shared config: DRF, Postgres, JWT, RBAC, Swagger, renderer
│   │   ├── dev.py                       ← DEBUG, runserver, local DB
│   │   └── prod.py                      ← secure, gunicorn, production DB
│   ├── urls.py                          ← mounts /api/, /api/docs/, /api/auth/, / (HTML)
│   ├── asgi.py / wsgi.py
│   └── celery.py                        ← stub only (commented out)
├── apps/
│   ├── accounts/                        ← User + JWT auth + RBAC
│   └── items/                           ← SAMPLE CRUD app (API + HTML) — copy me
├── common/                              ← shared building blocks
├── templates/                           ← HTML layer (base.html, login, home, items/*)
├── static/                              ← CSS/JS/images
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── docker/
│   ├── Dockerfile
│   └── entrypoint.sh
├── docker-compose.yml                 ← root (so `docker compose up` finds it)
├── docker-compose.override.yml        ← root; dev overrides auto-merged
├── manage.py
├── pyproject.toml                       ← ruff + pytest config
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

**Design principle:** `config/` = infrastructure; `apps/<name>/` = one business
domain each; `common/` = cross-cutting shared code. Adding a new domain = copy
`apps/items/`, rename, done.

### Apps live under `apps/` (app labels are dotted)
Apps are imported as `apps.accounts`, `apps.items`, etc. `base.py` inserts the
`apps/` dir on the path and lists `LOCAL_APPS` with full dotted labels so
`INSTALLED_APPS`, migrations, and `reverse()` all resolve correctly.

## 5. App Structure (the pattern every app follows)

Every app in `apps/` has the **same shape** (enforces "one responsibility"):

```
apps/items/
├── models.py          ← data + model-level invariants (Item)
├── services.py        ← LOGIC: create_item(), update_item(), list_items()
│                        (validation orchestration; raises AppError on bad input)
├── serializers.py     ← DRF serializers + field validation (API layer)
├── api_views.py       ← THIN: ItemViewSet (CRUD via DRF router) → calls services
├── views.py           ← THIN: HTML Class-Based Views (List/Create/Update/Delete)
├── forms.py           ← Django ModelForm (HTML validation)
├── urls.py            ← API routes + HTML routes
├── admin.py           ← Django admin registration
├── permissions.py     ← (optional) app-specific RBAC classes
├── migrations/
└── tests/
    ├── test_services.py   ← unit tests for logic (fast, no HTTP)
    ├── test_api.py        ← DRF APITestCase
    └── test_views.py      ← HTML view tests
```

**Why split views/services:** views stay thin (HTTP in/out only); `services.py`
holds logic so it is unit-testable without a request. This is the "light
services layer" — present when an app has logic, omitted when an app is trivial.

## 6. The `accounts` App (Auth + RBAC)

- **Custom User** (`apps/accounts/models.py`) — email-based login
  (`USERNAME_FIELD = "email"`), subclass of `AbstractUser`.
  *(Custom user from day 1 is a Django best practice; painful to add later.)*
- **JWT endpoints** (`api_views.py`) — mounted at `/api/auth/`:
  - `POST /api/auth/login` → access + refresh tokens
  - `POST /api/auth/refresh` → new access token
  - `POST /api/auth/verify` → token verification
- **RBAC permission classes** (`apps/accounts/permissions.py`):
  - `IsInRole("admin", "editor")` — checks `user.groups`
  - `HasPermission("items.add_item")` — checks Django `Permission`
  - Applied per-viewset/action, e.g.
    `permission_classes = [IsAuthenticated, IsInRole("admin")]`
- **HTML side** — `/login/` (session auth for templates), `/logout/`, `/me/`.
- **Seed data** — management command `seed_groups` creates `admin`, `editor`,
  `viewer` groups and assigns default Django permissions.

## 7. The `common/` Package (shared building blocks)

- `models.py` → `TimestampedModel` (abstract base: `created_at`, `updated_at`).
  Every model inherits it.
- `viewsets.py` → `BaseViewSet` (default pagination + permission hook).
- `pagination.py` → `DefaultPagination` — custom `PageNumberPagination`
  subclass whose `get_paginated_response` returns
  `{ page, size, count, total_pages, results }`. Query params: `?page=N&size=M`
  (defaults `page=1`, `size=20`, max `size=100`). No `next`/`previous` URLs.
- `permissions.py` → shared RBAC helpers reused across apps.
- `renderers.py` → **`EnvelopeJSONRenderer`** — wraps every response in the
  central envelope (see §8).
- `responses.py` → `ok(data, message)` / `created(...)` helpers (optional
  convenience; the renderer is what guarantees the shape).
- `exceptions.py` → **`AppError`** (business error) + custom DRF exception
  handler that produces the error envelope (see §8).

## 8. Central Response Format (success + error)

Every API response — list, retrieve, create, update, delete, and all errors —
shares one envelope, produced by `common/renderers.py::EnvelopeJSONRenderer`
plus the custom exception handler. No per-view code required.

### Envelope shape

**Success:**
```json
{
  "success": true,
  "message": "Item created.",
  "data": { "id": 1, "name": "Widget", "price": 9.99 },
  "errors": null
}
```

**List (pagination nested under `data`):**
```json
{
  "success": true,
  "message": "OK",
  "data": {
    "page": 1,
    "size": 20,
    "count": 42,
    "total_pages": 3,
    "results": [ { "id": 1, "name": "Widget" } ]
  },
  "errors": null
}
```
Clients request pages via query params: `GET /api/items/?page=2&size=20`.
Defaults: `page=1`, `size=20`, max `size=100`. No `next`/`previous` URL fields
(the client computes the next page from `page` and `total_pages`).

**Error:**
```json
{
  "success": false,
  "message": "Invalid input.",
  "data": null,
  "errors": { "name": ["This field is required."], "price": ["Must be greater than 0."] }
}
```

### Error → HTTP + `message`/`errors` mapping

| Situation | HTTP | `errors` content |
|-----------|------|------------------|
| Bad input (serializer) | 400 | field → list of messages |
| Business rule (`raise AppError`) | 422 | `{ "detail": ["..."] }` or field map |
| Not authenticated | 401 | `{ "detail": ["Authentication credentials were not provided."] }` |
| Wrong role/permission | 403 | `{ "detail": ["You do not have permission..."] }` |
| Not found | 404 | `{ "detail": ["Not found."] }` |
| Method not allowed | 405 | `{ "detail": ["Method '...' not allowed."] }` |
| Unexpected exception | 500 | full detail only when `DEBUG`; generic message in prod |

**Swagger consistency:** a `drf-spectacular` post-processing hook rewrites the
generated OpenAPI schema so the docs also show the envelope (otherwise the
schema describes only the inner `data`). This keeps `/api/docs/` truthful.

## 9. Data Flow

**API request** `POST /api/items/`:
```
HTTP request
 → DRF router → ItemViewSet.create()
   → ItemSerializer (validates input)             ← 400 on bad data
   → services.create_item(validated_data)         ← 422 AppError on business rule
     → Item model → Postgres
   → output serializer → 201 JSON
 → EnvelopeJSONRenderer wraps as { success, message, data, errors }
```

**HTML request** `GET /items/`:
```
HTTP request
 → urls.py → ItemListView (LoginRequiredMixin + role check)
   → services.list_items()
   → templates/items/item_list.html → HTML response
```

## 10. Validation (two layers + HTML)

- **API (input):** DRF serializer field/object validation
  (`serializer.validate_price()`, validators in `serializers.py`) → 400 envelope.
- **Business (invariants):** `services.py` enforces rules and raises `AppError`
  → 422 envelope.
- **HTML:** Django `ModelForm` / `forms.py` → form errors rendered in template.

## 11. API Documentation (Swagger / OpenAPI)

`drf-spectacular` introspects serializers/viewsets and generates the schema:
- **Swagger UI** → `GET /api/docs/`
- **ReDoc** → `GET /api/redoc/`
- **OpenAPI schema** → `GET /api/schema/`
- JWT **Authorize** button configured so protected endpoints can be tried live.
- `@extend_schema` used where automatic inference is insufficient.

## 12. Database — PostgreSQL (ORM)

- Postgres **16** container in `docker-compose.yml`.
- `psycopg` (v3) driver.
- ORM throughout — no raw SQL.
- `django-environ` parses `DATABASE_URL=postgres://user:pass@db:5432/dbname`.
- Migrations committed; `docker/entrypoint.sh` runs `migrate` on container start.

## 13. Docker ("superpower" setup)

- **`docker/Dockerfile`** — multi-stage:
  - `builder` stage creates a venv and installs dependencies.
  - `runtime` stage copies venv + code, runs as a **non-root user**, slim base.
- **`docker-compose.yml`** — `web` (gunicorn) + `db` (postgres) + named volumes
  + db healthcheck.
- **`docker-compose.override.yml`** — dev overrides: `runserver`, live code
  mount, `DEBUG=True`.
- **`docker/entrypoint.sh`** — waits for DB healthcheck, runs `python manage.py
  migrate`, collects static in prod, then execs the server.
- **`.dockerignore`** — excludes `.git`, `__pycache__`, `.env`, `node_modules`,
  local DB data, etc. (keeps images small, prevents secret leakage).
- Python pinned to **3.12-slim** inside Docker (host's 3.14 is irrelevant).

## 14. Settings & Environment

- `django-environ` reads `.env` (gitignored). `.env.example` is the committed
  template documenting every variable.
- `DJANGO_SETTINGS_MODULE`:
  - dev → `config.settings.dev`
  - prod → `config.settings.prod`
- Secrets/flags from env: `SECRET_KEY`, `DEBUG`, `DATABASE_URL`,
  `JWT_SIGNING_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
- `pyproject.toml` configures **ruff** (lint + format) and **pytest-django**.

## 15. Testing

- `pytest-django` + `factory-boy`.
- Three test layers per app:
  - `test_services.py` — pure logic (fast, no HTTP).
  - `test_api.py` — DRF `APITestCase` (covers CRUD + envelope shape + RBAC).
  - `test_views.py` — HTML views (`django.test.TestCase`).
- A shared `conftest.py` provides an authenticated client + seeded groups.

## 16. HTML / Template Layer

- `templates/base.html` — shared layout (nav, flash messages, CSRF).
- `templates/registration/login.html` — session login for the HTML side.
- `templates/items/` — `item_list.html`, `item_detail.html`, `item_form.html`,
  `item_confirm_delete.html` (DRF handles the API; CBVs handle HTML).
- Custom error pages: `404.html`, `403.html`, `500.html`.

## 17. Reuse Workflow

1. Push `django-scaffold` to GitHub and mark it a **template repository**.
2. New project → **"Use this template"** (or `git clone`).
3. Rename the folder; global find-replace the project name; rename `items` to
   your domain (or delete it).
4. Copy `.env.example` → `.env`.
5. `docker compose up` → APIs at `/api/`, docs at `/api/docs/`, HTML at `/`.

## 18. Deployment: Cloud Run + Cloud SQL (prod target)

Production target is **Google Cloud Run** (compute) + **Cloud SQL for Postgres**
(database). The connection strategy is env-driven so the same codebase runs
locally (Docker Postgres) and in prod (Cloud SQL) with no model/ORM changes.

### The Cloud Run connection trap
Cloud Run autoscales instances; each instance runs gunicorn workers that hold DB
connections. Under load the **total connections across all instances can exceed
Cloud SQL's limit** → `FATAL: too many connections`. This is the #1 gotcha of
this stack.

### Recommendation: use the Cloud SQL Python Connector — NOT PgBouncer
- **Do not self-host PgBouncer on Cloud Run.** It wants to be always-on; Cloud
  Run scales to zero, so a sidecar PgBouncer fights the platform.
- Use **`cloud-sql-python-connector`**: an in-process Python library (no sidecar)
  that handles IAM/passwordless auth, connects over the **unix socket**
  (`/cloudsql/<INSTANCE_CONNECTION_NAME>`), and **owns a bounded connection pool
  per instance**.

### Env-driven database config
`DATABASES["default"]` in `base.py` branches on `USE_CLOUD_SQL`:

| `USE_CLOUD_SQL` | Engine / driver | `CONN_MAX_AGE` | Pool |
|---|---|---|---|
| `false` (local/dev) | standard `psycopg` + `DATABASE_URL` | `60` (Docker reuse) | none / optional PgBouncer |
| `true` (Cloud Run) | `cloud-sql-python-connector` engine | **`0`** (let connector pool manage) | connector pool, `max_connections` ~4–8 |

When the connector owns the pool, set `CONN_MAX_AGE = 0` so Django does not
double-pool on top.

### Cap total connections
Cap Cloud Run `--max-instances` so the formula stays under Cloud SQL's limit:

```
max_instances  ×  connector_pool_size  <  Cloud SQL max_connections
   e.g. 20      ×         4            <      80      (leave headroom)
```

Bump the Cloud SQL tier if more headroom is needed.

### Secrets / config
- Cloud SQL credentials via **IAM database auth** (passwordless) or Secret Manager.
- `INSTANCE_CONNECTION_NAME`, `DB_NAME`, `DB_USER` from env / Cloud Run env vars.
- Cloud Run service account needs the **Cloud SQL Client** role.

### Connector added to prod requirements only
`cloud-sql-python-connector` lives in `requirements/prod.txt`, not `base.txt`, so
local dev isn't forced to install GCP libs.

> Implementation note: verify the exact connector version + Django/psycopg3
> engine snippet against current GCP docs at build time (the connector's pool
> API is the modern recommended path). Architecture above is stable guidance.

## 19. File & Media Storage (django-storages + Google Cloud Storage)

Cloud Run containers have an **ephemeral filesystem** — anything written to
local disk (user uploads, collected static) is lost when an instance scales
down. So in production, user **media must live in object storage** (GCS).

### Approach (env-driven)
`USE_GCS` toggles storage backends so the same code works locally and on Cloud
Run (Django 4.2+ `STORAGES` setting):

| `USE_GCS` | Media (`default`) | Static (`staticfiles`) |
|---|---|---|
| `false` (local/dev) | filesystem | filesystem |
| `true` (Cloud Run) | GCS via `storages.backends.gcloud.GoogleCloudStorage` | **Whitenoise** (served by the app) — GCS optional |

### Media (user uploads) → GCS via django-storages
- Backend: `storages.backends.gcloud.GoogleCloudStorage`.
- `GS_BUCKET_NAME`, `GS_PROJECT_ID` from env.
- Credentials: **Application Default Credentials (ADC)** on Cloud Run — the
  service account provides them, so no key file to manage. Locally, a service
  account key via `GOOGLE_APPLICATION_CREDENTIALS`.
- ACL: `GS_DEFAULT_ACL = "publicRead"` for public media, **or** signed URLs
  (`GS_QUERYSTRING_AUTH=True`, short expiry) for private files.
- `MEDIA_URL` points at the bucket (or CDN hostname).

### Static files
- **Whitenoise** serves collected static directly from the app container — the
  simplest reliable option on Cloud Run (no nginx). `collectstatic` runs at
  deploy in `docker/entrypoint.sh`.
- Optional: collect static into a **separate GCS bucket** fronted by Cloud CDN
  for higher volume — same `STORAGES["staticfiles"]` swap.

### Dependencies (prod only)
`whitenoise`, `django-storages`, `google-cloud-storage` → `requirements/prod.txt`.

### Cloud Run specifics
- Cloud Run service account needs **Storage Object Creator + Reader** on the bucket.
- Public media: make the bucket/objects public, or serve via signed URLs.
- CDN: put Cloud CDN / a load balancer in front of the media bucket for cache
  + latency (deferred — see §20).

## 20. Scale-Readiness & Operational Enhancements

Structured logging and a health-check endpoint are part of the scaffold
**baseline** (implemented in `common/logging.py` + `common/health.py`, wired in
`config/urls.py`). The rest are **deferred (YAGNI)** — add them to a project
only when it genuinely needs them. The structure is designed so all of these
slot in later without rewriting.

| Enhancement | Purpose | Status |
|---|---|---|
| Structured JSON logging (`common/logging.py`) | One JSON object per line; Cloud Logging/aggregators parse it; env `LOG_LEVEL` | ✅ **Applied now** |
| `/health/` endpoint (`common/health.py`) | `200`/`503` + DB ping for load balancers / uptime checks | ✅ **Applied now** |
| Connection pooling | Dev/self-hosted: Layer 1 `CONN_MAX_AGE=60` + `CONN_HEALTH_CHECKS=True`. **Cloud Run:** Cloud SQL connector pool, `CONN_MAX_AGE=0`. PgBouncer only for self-hosted fleets. | ⚙ Specified (§12, §18) |
| Redis cache backend | Cache querysets/responses; share HTML sessions across workers; ready broker for Celery | ⬜ Later |
| Background jobs (Celery + Redis) | Emails/heavy work off the request path (`config/celery.py` stub reserved) | ⬜ Later |
| DRF throttling / rate limiting | Protect public endpoints from abuse | ⬜ Later |
| Error tracking (Sentry) | Capture prod exceptions with full context | ⬜ Later |
| Metrics / tracing (Prometheus exporter) | Observe latency, error rate, throughput | ⬜ Later |
| Read replicas (DB router) | Spread read load | ⬜ Later |
| Media storage → GCS (`django-storages`) | Durable user uploads off the ephemeral Cloud Run FS | ⚙ Specified (§19) |
| Cloud CDN in front of GCS bucket | Cache + lower latency for media/static | ⬜ Later |
| CI/CD (GitHub Actions) | `ruff` + `pytest` on push | ⬜ Later (optional) |
| Orchestration (ECS/K8s) | When you outgrow Docker Compose / a single Cloud Run service | ⬜ Later |

### Wiring note (for when the rest of the scaffold is built)
- **Logging:** in `config/settings/base.py`, add:
  ```python
  from common.logging import LOGGING
  LOGGING = LOGGING
  ```
- **Health:** already routed at `/health/` via `config/urls.py`.

## 21. Open Questions

None. All architectural decisions resolved during brainstorming.
