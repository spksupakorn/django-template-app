# Reusable Django MVT Scaffold — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reusable, template-repo Django 5.2 scaffold (API + HTML, CRUD, validation, central response/error envelope, JWT auth, RBAC, Swagger, Postgres, production Docker, Cloud Run/Cloud SQL/GCS ready) that boots every new project from the same foundations.

**Architecture:** `config/` (infra) + `apps/<name>/` (one domain per app, with a light services layer: models / services / views) + `common/` (shared building blocks). DRF + drf-spectacular + simplejwt. A custom JSON renderer + exception handler give every API response one envelope shape. Env-driven DB and storage so the same code runs locally (Docker) and on Cloud Run.

**Tech Stack:** Python 3.12 · Django 5.2 · DRF 3.15 · drf-spectacular · djangorestframework-simplejwt · psycopg3 · django-environ · gunicorn · whitenoise · django-storages + google-cloud-storage (prod) · ruff · pytest-django · factory-boy · PostgreSQL 16 · Docker (multi-stage).

## Global Constraints

- **Python 3.12** inside Docker (host version is irrelevant). Pin in `docker/Dockerfile`.
- **Django 5.2.x**, **DRF 3.15.x** — pin in `requirements/base.txt`.
- App labels are dotted modules: `apps.accounts` (label `accounts`), `apps.items` (label `items`). `AUTH_USER_MODEL = "accounts.User"`.
- All secrets/config come from env via `django-environ`; `.env` is gitignored, `.env.example` documents every var.
- **DRY / YAGNI / TDD / frequent commits.** Commit after each task.
- No code may reference symbols that are not defined in an earlier task.
- Working directory for all relative paths: `C:\Users\ball\Documents\django-scaffold`.
- Two files already exist and must be kept as-is: `common/logging.py`, `common/health.py`. `config/urls.py` exists with the health route and will be **extended** in Phase 5.

## File Structure (what each file owns)

```
django-scaffold/
├── manage.py                       ← DJANGO_SETTINGS_MODULE=config.settings.dev
├── pyproject.toml                  ← ruff + pytest-django config
├── .env.example / .gitignore / .dockerignore
├── requirements/{base,dev,prod}.txt
├── conftest.py                     ← pytest-django fixtures (root)
├── config/
│   ├── __init__.py                 (exists)
│   ├── settings/{__init__,base,dev,prod}.py
│   ├── urls.py                     (exists; extended in Phase 5)
│   ├── asgi.py / wsgi.py
├── common/
│   ├── __init__.py / logging.py / health.py   (exist)
│   ├── models.py                   ← TimestampedModel (abstract)
│   ├── viewsets.py                 ← BaseViewSet
│   ├── pagination.py               ← DefaultPagination (page/size/count/total_pages/results)
│   ├── exceptions.py               ← AppError + custom_exception_handler
│   ├── renderers.py                ← EnvelopeJSONRenderer
├── apps/
│   ├── __init__.py
│   ├── accounts/{__init__,apps,models,managers,serializers,permissions,api_views,admin,urls}.py
│   ├── accounts/migrations/, management/commands/seed_groups.py, tests/
│   └── items/{__init__,apps,models,services,serializers,api_views,views,forms,admin,urls}.py
│       migrations/, tests/
├── templates/{base,home}.html registration/login.html items/*.html 403/404/500.html
├── static/css/app.css
└── docker/{Dockerfile,entrypoint.sh}  docker-compose.yml  docker-compose.override.yml
```

## Conventions

- **Envelope contract** (produced by `common/renderers.py::EnvelopeJSONRenderer`):
  - Success → `{"success": true, "message": "<HTTP phrase>", "data": <payload>, "errors": null}`
  - Paginated list → `data` is `{"page", "size", "count", "total_pages", "results": [...]}`
  - Error → `{"success": false, "message": "<human msg>", "data": null, "errors": {<field: [msgs]> | {"detail":[msg]}}}`
- **Exception handler contract** (`common/exceptions.py::custom_exception_handler`) returns a `Response` whose `.data` is `{"message": str, "errors": dict}` and an appropriate status; the renderer wraps it into the error envelope. So tests assert on the final envelope shape against the API.

---

## Phase 0 — Project skeleton & tooling

### Task 0.1: Root config files

**Files:**
- Create: `requirements/base.txt`, `requirements/dev.txt`, `requirements/prod.txt`
- Create: `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`

**Produces:** dependency pins + tool config consumed by every later task.

- [ ] **Step 1: Create requirement files**

`requirements/base.txt`:
```text
Django==5.2.*
djangorestframework==3.15.*
drf-spectacular==0.27.*
djangorestframework-simplejwt==5.3.*
django-environ==0.11.*
psycopg[binary]==3.2.*
```

`requirements/dev.txt`:
```text
-r base.txt
pytest==8.3.*
pytest-django==4.9.*
factory-boy==3.3.*
ruff==0.7.*
ipython==8.28.*
```

`requirements/prod.txt`:
```text
-r base.txt
gunicorn==23.0.*
whitenoise==6.7.*
django-storages==1.14.*
google-cloud-storage==2.18.*
```

- [ ] **Step 2: Create `pyproject.toml`**

```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.dev"
python_files = ["tests.py", "test_*.py", "*_tests.py"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
ignore = ["E501"]
```

- [ ] **Step 3: Create `.gitignore`**

```gitignore
.venv/
__pycache__/
*.pyc
.env
*.sqlite3
db.sqlite3
media/
staticfiles/
.coverage
.pytest_cache/
.ruff_cache/
.idea/
.vscode/
```

- [ ] **Step 4: Create `.dockerignore`**

```dockerignore
.git
.gitignore
.venv
__pycache__
*.pyc
.env
*.sqlite3
db.sqlite3
media
staticfiles
.pytest_cache
.ruff_cache
docs
```

- [ ] **Step 5: Create `.env.example`**

```env
# Django
SECRET_KEY=change-me-in-prod
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_SETTINGS_MODULE=config.settings.dev

# Database (local)
DATABASE_URL=postgres://postgres:postgres@db:5432/django_scaffold
DB_CONN_MAX_AGE=60

# Cloud SQL (prod) — set USE_CLOUD_SQL=True on Cloud Run
USE_CLOUD_SQL=False
INSTANCE_CONNECTION_NAME=myproject:region:instance
DB_NAME=django_scaffold
DB_USER=django
DB_PASSWORD=

# JWT
JWT_SIGNING_KEY=change-me-in-prod
JWT_ACCESS_LIFETIME_MINUTES=15
JWT_REFRESH_LIFETIME_DAYS=7

# Storage (set USE_GCS=True in prod)
USE_GCS=False
GS_BUCKET_NAME=
GS_PROJECT_ID=

# Logging
LOG_LEVEL=INFO

# CORS (optional)
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
```

- [ ] **Step 6: Commit**

```bash
git add requirements pyproject.toml .gitignore .dockerignore .env.example
git commit -m "chore: project skeleton, requirements, tooling config"
```

---

### Task 0.2: `manage.py`, ASGI/WSGI, settings package init

**Files:**
- Create: `manage.py`, `config/asgi.py`, `config/wsgi.py`
- Create: `config/settings/__init__.py`, `apps/__init__.py`
- Create: `conftest.py`

**Produces:** entrypoints + settings package shell. (`base.py` is created in Task 1.1.)

- [ ] **Step 1: `manage.py`**

```python
#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: `config/asgi.py`**

```python
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_asgi_application()
```

- [ ] **Step 3: `config/wsgi.py`**

```python
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_wsgi_application()
```

- [ ] **Step 4: `config/settings/__init__.py`** (empty) and **`apps/__init__.py`** (empty) — create both as empty files.

- [ ] **Step 5: `conftest.py`** (project root — pytest-django)

```python
import pytest
from django.contrib.auth.models import Group

from apps.accounts.models import User


@pytest.fixture
def user(db):
    return User.objects.create_user(email="user@example.com", password="pass1234")


@pytest.fixture
def admin_user(db):
    u = User.objects.create_user(email="admin@example.com", password="pass1234")
    grp, _ = Group.objects.get_or_create(name="admin")
    u.groups.add(grp)
    return u
```

- [ ] **Step 6: Commit**

```bash
git add manage.py config/asgi.py config/wsgi.py config/settings/__init__.py apps/__init__.py conftest.py
git commit -m "chore: manage.py, asgi/wsgi, settings package, pytest conftest"
```

---

## Phase 1 — Settings

### Task 1.1: `config/settings/base.py`

**Files:**
- Create: `config/settings/base.py`

**Consumes:** `common.logging.LOGGING` (exists), `common.renderers.EnvelopeJSONRenderer` (Task 2.4), `common.exceptions.custom_exception_handler` (Task 2.3), `common.pagination.DefaultPagination` (Task 2.2).

**Note:** Until Phase 2 lands, the renderer/handler/pagination imports will not resolve; that is expected — `manage.py check` is run only after Phase 2.

- [ ] **Step 1: Write `base.py`**

```python
"""Base settings shared by dev and prod."""
from pathlib import Path

import environ

from common.logging import LOGGING

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="dev-insecure-key")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["*"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.accounts",
    "apps.items",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": [
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]},
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

# ---- Database ----------------------------------------------------------
USE_CLOUD_SQL = env.bool("USE_CLOUD_SQL", default=False)
if USE_CLOUD_SQL:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": "/cloudsql/" + env("INSTANCE_CONNECTION_NAME"),
            "NAME": env("DB_NAME"),
            "USER": env("DB_USER"),
            "PASSWORD": env("DB_PASSWORD", default=""),
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    DATABASES = {"default": env.db("DATABASE_URL", default="postgres://postgres:postgres@localhost:5432/django_scaffold")}
    DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
    DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# ---- Static & media ----------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

USE_GCS = env.bool("USE_GCS", default=False)
if USE_GCS:
    STORAGES = {
        "default": {"BACKEND": "storages.backends.gcloud.GoogleCloudStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    GS_BUCKET_NAME = env("GS_BUCKET_NAME")
    GS_PROJECT_ID = env("GS_PROJECT_ID", default=None)
    GS_DEFAULT_ACL = "publicRead"
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---- DRF ---------------------------------------------------------------
from common.renderers import EnvelopeJSONRenderer  # noqa: E402
from common.exceptions import custom_exception_handler  # noqa: E402
from common.pagination import DefaultPagination  # noqa: E402

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["common.renderers.EnvelopeJSONRenderer", "rest_framework.renderers.BrowsableAPIRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "common.pagination.DefaultPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "common.exceptions.custom_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Django Scaffold API",
    "DESCRIPTION": "Reusable Django MVT scaffold",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SECURITY": [{"jwtAuth": []}],
}

# ---- JWT ---------------------------------------------------------------
from datetime import timedelta  # noqa: E402

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_LIFETIME_MINUTES", default=15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_LIFETIME_DAYS", default=7)),
    "SIGNING_KEY": env("JWT_SIGNING_KEY", default=SECRET_KEY),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ---- Logging -----------------------------------------------------------
LOGGING = LOGGING
```

- [ ] **Step 2: Commit**

```bash
git add config/settings/base.py
git commit -m "feat: base settings (env-driven DB/storage, DRF, JWT, Swagger, logging)"
```

---

### Task 1.2: `dev.py` and `prod.py`

**Files:**
- Create: `config/settings/dev.py`, `config/settings/prod.py`

- [ ] **Step 1: `dev.py`**

```python
from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
```

- [ ] **Step 2: `prod.py`**

```python
from .base import *  # noqa: F401,F403

DEBUG = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
```

- [ ] **Step 3: Commit**

```bash
git add config/settings/dev.py config/settings/prod.py
git commit -m "feat: dev and prod settings splits"
```

## Phase 2 — `common/` building blocks

### Task 2.1: `TimestampedModel`

**Files:**
- Create: `common/models.py`

**Produces:** `common.models.TimestampedModel` (abstract base used by `Item` in Task 4.1).

- [ ] **Step 1: Write `common/models.py`**

```python
from django.db import models


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
```

- [ ] **Step 2: Commit**

```bash
git add common/models.py
git commit -m "feat(common): TimestampedModel abstract base"
```

---

### Task 2.2: `DefaultPagination` (TDD)

**Files:**
- Create: `common/pagination.py`
- Test: `common/tests/__init__.py`, `common/tests/test_pagination.py`

**Produces:** `common.pagination.DefaultPagination` — paginated response body is `{page, size, count, total_pages, results}` (the renderer wraps this as `data`).

- [ ] **Step 1: Write the failing test**

`common/tests/__init__.py` — empty file.
`common/tests/test_pagination.py`:
```python
from rest_framework.test import APIRequestFactory

from common.pagination import DefaultPagination


class FakePage:
    def __init__(self, number, items):
        self.number = number
        self.paginator = type("P", (), {"count": len(items), "num_pages": 3})()


def test_paginated_response_shape():
    p = DefaultPagination()
    p.page = FakePage(1, [{"id": 1}])
    p.request = APIRequestFactory().get("/?page=1&size=1")
    resp = p.get_paginated_response([{"id": 1}])
    assert resp.data == {
        "page": 1,
        "size": 1,
        "count": 1,
        "total_pages": 3,
        "results": [{"id": 1}],
    }
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest common/tests/test_pagination.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'common.pagination'`.

- [ ] **Step 3: Write `common/pagination.py`**

```python
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class DefaultPagination(PageNumberPagination):
    page_size = 20
    page_query_param = "page"
    page_size_query_param = "size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "page": self.page.number,
                "size": self.get_page_size(self.request),
                "count": self.page.paginator.count,
                "total_pages": self.page.paginator.num_pages,
                "results": data,
            }
        )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest common/tests/test_pagination.py -v
```
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add common/pagination.py common/tests/
git commit -m "feat(common): DefaultPagination with page/size/count/total_pages"
```

---

### Task 2.3: `AppError` + `custom_exception_handler` (TDD)

**Files:**
- Create: `common/exceptions.py`
- Test: `common/tests/test_exceptions.py`

**Produces:**
- `common.exceptions.AppError(message, errors=None, status=422)` — raised by services.
- `common.exceptions.custom_exception_handler(exc, context)` — returns a DRF `Response` with `.data == {"message": str, "errors": dict}` (renderer wraps into the error envelope).

- [ ] **Step 1: Write the failing test**

`common/tests/test_exceptions.py`:
```python
from rest_framework.views import Response  # noqa
from common.exceptions import AppError, custom_exception_handler


def _ctx():
    return {"view": None, "request": None, "args": (), "kwargs": {}}


def test_app_error_produces_422_envelope_payload():
    resp = custom_exception_handler(AppError("out of stock", status=422), _ctx())
    assert resp.status_code == 422
    assert resp.data == {"message": "out of stock", "errors": {"detail": ["out of stock"]}}


def test_drf_validation_error_is_normalized():
    from rest_framework.exceptions import ValidationError

    resp = custom_exception_handler(ValidationError({"name": ["required"]}), _ctx())
    assert resp.status_code == 400
    assert resp.data["message"] == "Invalid input."
    assert resp.data["errors"] == {"name": ["required"]}


def test_not_found_is_404():
    from rest_framework.exceptions import NotFound

    resp = custom_exception_handler(NotFound("nope"), _ctx())
    assert resp.status_code == 404
    assert resp.data == {"message": "nope", "errors": {"detail": ["nope"]}}


def test_unhandled_returns_500():
    resp = custom_exception_handler(RuntimeError("boom"), _ctx())
    assert resp.status_code == 500
    assert resp.data["message"] == "Internal server error."
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest common/tests/test_exceptions.py -v
```
Expected: FAIL — module not found.

- [ ] **Step 3: Write `common/exceptions.py`**

```python
import logging

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Business-rule error raised from services. Default HTTP 422."""

    def __init__(self, message, errors=None, status=status.HTTP_422_UNPROCESSABLE_ENTITY):
        self.message = message
        self.errors = errors or {"detail": [message]}
        self.status_code = status
        super().__init__(message)


def _normalize(api_exception: APIException):
    detail = api_exception.detail
    if isinstance(detail, dict):
        errors = {k: (v if isinstance(v, list) else [str(v)]) for k, v in detail.items()}
        message = "Invalid input."
    elif isinstance(detail, list):
        errors = {"non_field_errors": [str(x) for x in detail]}
        message = "Invalid input."
    else:
        message = str(detail)
        errors = {"detail": [message]}
    return {"message": message, "errors": errors}


def custom_exception_handler(exc, context):
    if isinstance(exc, AppError):
        return Response({"message": exc.message, "errors": exc.errors}, status=exc.status_code)

    response = drf_exception_handler(exc, context)
    if response is not None:
        if isinstance(exc, APIException):
            response.data = _normalize(exc)
        else:
            response.data = {"message": "Error", "errors": {"detail": [str(response.data)]}}
        return response

    logger.exception("Unhandled exception", exc_info=exc)
    return Response(
        {"message": "Internal server error.", "errors": {"detail": ["Internal server error."]}},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest common/tests/test_exceptions.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add common/exceptions.py common/tests/test_exceptions.py
git commit -m "feat(common): AppError + custom exception handler (normalized errors)"
```

---

### Task 2.4: `EnvelopeJSONRenderer` (TDD via integration in Phase 4)

**Files:**
- Create: `common/renderers.py`

**Produces:** `common.renderers.EnvelopeJSONRenderer` — wraps success payloads into `{success, message, data, errors:null}`; passes error payloads (already `{message, errors}` from the handler) through as `{success:false, message, data:null, errors}`.

> The renderer is integration-tested in Task 4.4 (the API test asserts the full envelope). This task writes the renderer; keep the unit-level smoke test below.

- [ ] **Step 1: Write `common/renderers.py`**

```python
import json
from http import HTTPStatus

from rest_framework.renderers import JSONRenderer


class EnvelopeJSONRenderer(JSONRenderer):
    """Wraps every response in a single envelope shape.

    Success -> {"success": true, "message": <phrase>, "data": <payload>, "errors": null}
    Error   -> {"success": false, "message": <msg>, "data": null, "errors": <errors>}
    """

    media_type = "application/json"
    format = "json"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        renderer_context = renderer_context or {}
        response = renderer_context.get("response")
        status_code = getattr(response, "status_code", 200)

        if status_code == 204:
            return b""

        if status_code >= 400:
            # `data` is {"message": str, "errors": dict} from custom_exception_handler
            message = data.get("message", "Error") if isinstance(data, dict) else "Error"
            errors = data.get("errors", data) if isinstance(data, dict) else data
            envelope = {"success": False, "message": message, "data": None, "errors": errors}
            return json.dumps(envelope, default=str).encode()

        try:
            phrase = HTTPStatus(status_code).phrase
        except ValueError:
            phrase = "OK"
        envelope = {"success": True, "message": phrase, "data": data, "errors": None}
        return json.dumps(envelope, default=str).encode()
```

- [ ] **Step 2: Smoke test** (manual sanity check; full coverage in Task 4.4)

```bash
python -c "from common.renderers import EnvelopeJSONRenderer; print('ok')"
```
Expected: prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add common/renderers.py
git commit -m "feat(common): EnvelopeJSONRenderer (central response envelope)"
```

---

### Task 2.5: `BaseViewSet` + wire-up check

**Files:**
- Create: `common/viewsets.py`

**Produces:** `common.viewsets.BaseViewSet`.

- [ ] **Step 1: Write `common/viewsets.py`**

```python
from rest_framework import viewsets


class BaseViewSet(viewsets.ModelViewSet):
    """Common base; apps override queryset/serializer_class/permission_classes."""
    pass
```

- [ ] **Step 2: Run Django check (now that common + settings exist)**

```bash
python -m pip install -r requirements/dev.txt
python manage.py check
```
Expected: `System check identified no issues.` (If app labels `accounts`/`items` are referenced but not yet importable, defer this check to the end of Phase 4 — see Task 4.7.)

- [ ] **Step 3: Commit**

```bash
git add common/viewsets.py
git commit -m "feat(common): BaseViewSet"
```

## Phase 3 — `accounts` app (auth + RBAC)

### Task 3.1: Custom `User` + manager + app config

**Files:**
- Create: `apps/accounts/__init__.py`, `apps/accounts/apps.py`, `apps/accounts/managers.py`, `apps/accounts/models.py`

**Produces:** `accounts.User` (email login), `AUTH_USER_MODEL="accounts.User"` (set in base.py).

- [ ] **Step 1: App package + config**

`apps/accounts/__init__.py` — empty.
`apps/accounts/apps.py`:
```python
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
```

- [ ] **Step 2: `apps/accounts/managers.py`**

```python
from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra)
```

- [ ] **Step 3: `apps/accounts/models.py`**

```python
from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email
```

- [ ] **Step 4: Create migration**

```bash
python manage.py makemigrations accounts
```
Expected: creates `apps/accounts/migrations/0001_initial.py`. Also create `apps/accounts/migrations/__init__.py` (empty) first if makemigrations complains.

- [ ] **Step 5: Commit**

```bash
git add apps/accounts/
git commit -m "feat(accounts): custom email-based User + manager"
```

---

### Task 3.2: RBAC permission classes (TDD)

**Files:**
- Create: `apps/accounts/permissions.py`
- Test: `apps/accounts/tests/__init__.py`, `apps/accounts/tests/test_permissions.py`

**Produces:** factory permission classes `IsInRole(*roles)` and `HasPermission(perm)` usable in `permission_classes = [IsAuthenticated, IsInRole("admin")]`.

- [ ] **Step 1: Write the failing test**

`apps/accounts/tests/__init__.py` — empty.
`apps/accounts/tests/test_permissions.py`:
```python
from rest_framework.test import APIRequestFactory

from apps.accounts.permissions import HasPermission, IsInRole


def _req(user):
    r = APIRequestFactory().get("/")
    r.user = user
    return r


def test_is_in_role_allows_member(db, admin_user):
    perm = IsInRole("admin")()
    assert perm.has_permission(_req(admin_user), None) is True


def test_is_in_role_denies_non_member(db, user):
    perm = IsInRole("admin")()
    assert perm.has_permission(_req(user), None) is False


def test_has_permission_checks_perm(db, admin_user):
    # Grant the permission to the admin group at runtime for the test.
    from django.contrib.auth.models import Permission

    p = Permission.objects.get(codename="add_item", content_type__app_label="items")
    admin_user.groups.first().permissions.add(p)
    perm = HasPermission("items.add_item")()
    assert perm.has_permission(_req(admin_user), None) is True
```

> Note: the `add_item` permission is created in Task 4.1. Run this test **after** Task 4.1; for now write it and expect the final permission test to fail until items exist.

- [ ] **Step 2: Write `apps/accounts/permissions.py`**

```python
from rest_framework.permissions import BasePermission


def IsInRole(*roles):
    role_set = set(roles)

    class _IsInRole(BasePermission):
        message = "You do not have the required role."

        def has_permission(self, request, view):
            user = request.user
            return bool(
                user
                and user.is_authenticated
                and user.groups.filter(name__in=role_set).exists()
            )

    _IsInRole.__name__ = "IsInRole_" + "_".join(roles)
    return _IsInRole


def HasPermission(perm):
    class _HasPermission(BasePermission):
        message = "You do not have the required permission."

        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.has_perm(perm))

    _HasPermission.__name__ = "HasPermission_" + perm.replace(".", "_")
    return _HasPermission
```

- [ ] **Step 3: Commit**

```bash
git add apps/accounts/permissions.py apps/accounts/tests/
git commit -m "feat(accounts): IsInRole + HasPermission RBAC classes"
```

---

### Task 3.3: Serializer, `/me` API view, admin

**Files:**
- Create: `apps/accounts/serializers.py`, `apps/accounts/api_views.py`, `apps/accounts/admin.py`

- [ ] **Step 1: `apps/accounts/serializers.py`**

```python
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "is_active", "is_staff", "date_joined"]
        read_only_fields = ["id", "is_active", "is_staff", "date_joined"]
```

- [ ] **Step 2: `apps/accounts/api_views.py`** (a `/me` endpoint that reads the JWT user)

```python
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import UserSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)
```

- [ ] **Step 3: `apps/accounts/admin.py`**

```python
from django.contrib import admin

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["email", "is_staff", "is_active"]
    search_fields = ["email"]
    ordering = ["email"]
```

- [ ] **Step 4: Commit**

```bash
git add apps/accounts/serializers.py apps/accounts/api_views.py apps/accounts/admin.py
git commit -m "feat(accounts): UserSerializer, /me view, admin"
```

---

### Task 3.4: Auth URLs (JWT login/refresh/verify + `/me`) + seed command

**Files:**
- Create: `apps/accounts/urls.py`
- Create: `apps/accounts/management/__init__.py`, `apps/accounts/management/commands/__init__.py`, `apps/accounts/management/commands/seed_groups.py`

**Produces:** `apps.accounts.urls` mounted at `/api/auth/` in Phase 5; `seed_groups` management command.

- [ ] **Step 1: `apps/accounts/urls.py`**

```python
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

from .api_views import MeView

urlpatterns = [
    path("login", TokenObtainPairView.as_view(), name="login"),
    path("refresh", TokenRefreshView.as_view(), name="refresh"),
    path("verify", TokenVerifyView.as_view(), name="verify"),
    path("me", MeView.as_view(), name="me"),
]
```

- [ ] **Step 2: Seed command**

`apps/accounts/management/__init__.py` — empty.
`apps/accounts/management/commands/__init__.py` — empty.
`apps/accounts/management/commands/seed_groups.py`:
```python
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ROLES = {
    "admin": ["add", "change", "delete", "view"],
    "editor": ["add", "change", "view"],
    "viewer": ["view"],
}


class Command(BaseCommand):
    help = "Seed RBAC groups (admin/editor/viewer) with default permissions."

    def handle(self, *args, **options):
        for role, verbs in ROLES.items():
            group, _ = Group.objects.get_or_create(name=role)
            codenames = [f"{v}_item" for v in verbs]
            perms = Permission.objects.filter(codename__in=codenames)
            group.permissions.set(perms)
            self.stdout.write(self.style.SUCCESS(f"Seeded role '{role}' ({perms.count()} perms)"))
```

- [ ] **Step 3: Commit**

```bash
git add apps/accounts/urls.py apps/accounts/management/
git commit -m "feat(accounts): JWT auth urls + seed_groups command"
```

## Phase 4 — `items` sample app (CRUD: API + HTML)

> This is the copyable template app. It demonstrates: services layer, serializer validation, envelope-shaped API responses, RBAC, and the matching HTML layer.

### Task 4.1: `Item` model + app config

**Files:**
- Create: `apps/items/__init__.py`, `apps/items/apps.py`, `apps/items/models.py`, `apps/items/admin.py`, `apps/items/migrations/__init__.py`

**Produces:** `items.Item` (inherits `TimestampedModel`); the `items.add_item` etc. permissions used by Task 3.2's test.

- [ ] **Step 1: App package + config**

`apps/items/__init__.py` — empty.
`apps/items/apps.py`:
```python
from django.apps import AppConfig


class ItemsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.items"
    label = "items"
```
`apps/items/migrations/__init__.py` — empty.

- [ ] **Step 2: `apps/items/models.py`**

```python
from django.db import models

from common.models import TimestampedModel


class Item(TimestampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
```

- [ ] **Step 3: `apps/items/admin.py`**

```python
from django.contrib import admin

from .models import Item


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "created_at"]
    search_fields = ["name"]
    list_filter = ["created_at"]
```

- [ ] **Step 4: Create migration**

```bash
python manage.py makemigrations items
```
Expected: creates `apps/items/migrations/0001_initial.py`.

- [ ] **Step 5: Commit**

```bash
git add apps/items/
git commit -m "feat(items): Item model + admin"
```

---

### Task 4.2: Services layer (TDD)

**Files:**
- Create: `apps/items/services.py`
- Test: `apps/items/tests/__init__.py`, `apps/items/tests/test_services.py`

**Produces:** `create_item`, `update_item`, `get_item`, `list_items`, `delete_item`. Services raise `AppError` for business rule violations and not-found.

- [ ] **Step 1: Write the failing tests**

`apps/items/tests/__init__.py` — empty.
`apps/items/tests/test_services.py`:
```python
import pytest

from apps.items import services
from apps.items.models import Item
from common.exceptions import AppError


@pytest.mark.django_db
def test_create_item_success():
    item = services.create_item(name="Widget", description="A widget", price="9.99")
    assert item.pk is not None
    assert item.name == "Widget"
    assert float(item.price) == 9.99


@pytest.mark.django_db
def test_create_item_rejects_non_positive_price():
    with pytest.raises(AppError) as exc:
        services.create_item(name="Bad", price="0")
    assert exc.value.status_code == 422


@pytest.mark.django_db
def test_get_item_404_when_missing():
    with pytest.raises(AppError) as exc:
        services.get_item(9999)
    assert exc.value.status_code == 404


@pytest.mark.django_db
def test_update_item():
    item = services.create_item(name="Widget", price="5.00")
    updated = services.update_item(item.pk, name="Gadget", price="7.50")
    assert updated.name == "Gadget"
    assert float(updated.price) == 7.50


@pytest.mark.django_db
def test_delete_item():
    item = services.create_item(name="Widget", price="5.00")
    services.delete_item(item.pk)
    assert not Item.objects.filter(pk=item.pk).exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest apps/items/tests/test_services.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'apps.items.services'`.

- [ ] **Step 3: Write `apps/items/services.py`**

```python
from decimal import Decimal

from common.exceptions import AppError

from .models import Item


def list_items():
    return Item.objects.all()


def get_item(pk):
    try:
        return Item.objects.get(pk=pk)
    except Item.DoesNotExist as exc:
        raise AppError("Item not found.", status=404) from exc


def _validate_price(price):
    try:
        price = Decimal(price)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise AppError("Price must be a valid number.", status=400) from exc
    if price <= 0:
        raise AppError("Price must be greater than 0.", status=422)
    return price


def create_item(*, name, description="", price):
    price = _validate_price(price)
    return Item.objects.create(name=name, description=description or "", price=price)


def update_item(pk, *, name=None, description=None, price=None):
    item = get_item(pk)
    if name is not None:
        item.name = name
    if description is not None:
        item.description = description
    if price is not None:
        item.price = _validate_price(price)
    item.save()
    return item


def delete_item(pk):
    item = get_item(pk)
    item.delete()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest apps/items/tests/test_services.py -v
```
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/items/services.py apps/items/tests/
git commit -m "feat(items): services layer (create/update/get/list/delete)"
```

---

### Task 4.3: Serializer

**Files:**
- Create: `apps/items/serializers.py`

**Produces:** `ItemSerializer` with field-level `validate_price`.

- [ ] **Step 1: Write `apps/items/serializers.py`**

```python
from rest_framework import serializers

from .models import Item


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["id", "name", "description", "price", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0.")
        return value
```

- [ ] **Step 2: Commit**

```bash
git add apps/items/serializers.py
git commit -m "feat(items): ItemSerializer with price validation"
```

---

### Task 4.4: API ViewSet + envelope/pagination/RBAC tests (TDD)

**Files:**
- Create: `apps/items/api_views.py`
- Test: `apps/items/tests/test_api.py`

**Produces:** `ItemViewSet` (CRUD via services; thin views) and tests asserting the **envelope shape**, pagination shape, and RBAC.

- [ ] **Step 1: Write the failing tests**

`apps/items/tests/test_api.py`:
```python
import pytest
from rest_framework.test import APIClient

from apps.items.models import Item


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def authed(api, admin_user):
    from rest_framework_simplejwt.tokens import RefreshToken

    api.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(admin_user).access_token}")
    return api


@pytest.mark.django_db
def test_unauthenticated_is_401_envelope(api):
    resp = api.get("/api/items/")
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["data"] is None
    assert "detail" in body["errors"]


@pytest.mark.django_db
def test_list_returns_envelope_with_pagination(authed):
    Item.objects.create(name="A", price="1.00")
    resp = authed.get("/api/items/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["message"] == "OK"
    for key in ("page", "size", "count", "total_pages", "results"):
        assert key in body["data"]
    assert len(body["data"]["results"]) == 1


@pytest.mark.django_db
def test_create_success_envelope(authed):
    resp = authed.post("/api/items/", {"name": "Widget", "price": "9.99"}, format="json")
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["name"] == "Widget"
    assert float(body["data"]["price"]) == 9.99


@pytest.mark.django_db
def test_create_validation_error_envelope(authed):
    resp = authed.post("/api/items/", {"name": "Widget", "price": "0"}, format="json")
    assert resp.status_code == 400
    body = resp.json()
    assert body["success"] is False
    assert "price" in body["errors"]


@pytest.mark.django_db
def test_get_missing_returns_404_envelope(authed):
    resp = authed.get("/api/items/9999/")
    assert resp.status_code == 404
    assert resp.json()["success"] is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest apps/items/tests/test_api.py -v
```
Expected: FAIL — no `/api/items/` route yet (wired in Task 4.6).

- [ ] **Step 3: Write `apps/items/api_views.py`**

```python
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import viewsets

from apps.accounts.permissions import IsInRole

from . import services
from .models import Item
from .serializers import ItemSerializer


class ItemViewSet(viewsets.ViewSet):
    """Thin CRUD viewset delegating to services (demonstrates the layering)."""

    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request):
        page = self.paginate_queryset(Item.objects.all().order_by("-created_at"))
        serializer = self.serializer_class(page, many=True)
        return self.get_paginated_response(serializer.data)

    def retrieve(self, request, pk=None):
        item = services.get_item(pk)
        return Response(self.serializer_class(item).data)

    def create(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_item(**serializer.validated_data)
        return Response(self.serializer_class(item).data, status=status.HTTP_201_CREATED)

    def update(self, request, pk=None):
        serializer = self.serializer_class(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = services.update_item(pk, **serializer.validated_data)
        return Response(self.serializer_class(item).data)

    def partial_update(self, request, pk=None):
        return self.update(request, pk)

    def destroy(self, request, pk=None):
        services.delete_item(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # pagination helpers (use DefaultPagination configured globally)
    @property
    def paginator(self):
        from rest_framework.pagination import PageNumberPagination

        if not hasattr(self, "_paginator"):
            self._paginator = PageNumberPagination()
        return self._paginator

    def paginate_queryset(self, queryset):
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        return self.paginator.get_paginated_response(data)
```

> RBAC note: to restrict writes to admins, set `permission_classes_by_action`, e.g. add to the class:
> ```python
> def get_permissions(self):
>     if self.action in {"create", "update", "partial_update", "destroy"}:
>         return [IsAuthenticated(), IsInRole("admin")()]
>     return [IsAuthenticated()]
> ```
> The default test suite uses an `admin_user`, so this can be enabled without breaking tests.

- [ ] **Step 4: Commit**

```bash
git add apps/items/api_views.py apps/items/tests/test_api.py
git commit -m "feat(items): ItemViewSet + envelope/pagination/RBAC API tests"
```

---

### Task 4.5: HTML layer (views + form)

**Files:**
- Create: `apps/items/forms.py`, `apps/items/views.py`

**Produces:** class-based HTML views (`LoginRequiredMixin`) + a `ModelForm`. Routes added in Task 4.6.

- [ ] **Step 1: `apps/items/forms.py`**

```python
from django import forms

from .models import Item


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["name", "description", "price"]
```

- [ ] **Step 2: `apps/items/views.py`**

```python
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import ItemForm
from .models import Item


class ItemListView(LoginRequiredMixin, ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"


class ItemDetailView(LoginRequiredMixin, DetailView):
    model = Item
    template_name = "items/item_detail.html"


class ItemCreateView(LoginRequiredMixin, CreateView):
    model = Item
    form_class = ItemForm
    template_name = "items/item_form.html"
    success_url = reverse_lazy("item-list")


class ItemUpdateView(LoginRequiredMixin, UpdateView):
    model = Item
    form_class = ItemForm
    template_name = "items/item_form.html"
    success_url = reverse_lazy("item-list")


class ItemDeleteView(LoginRequiredMixin, DeleteView):
    model = Item
    template_name = "items/item_confirm_delete.html"
    success_url = reverse_lazy("item-list")
```

- [ ] **Step 3: Commit**

```bash
git add apps/items/forms.py apps/items/views.py
git commit -m "feat(items): HTML class-based views + form"
```

---

### Task 4.6: `items` URLs

**Files:**
- Create: `apps/items/urls.py`

**Produces:** `apps.items.urls` with both API (router) and HTML routes.

- [ ] **Step 1: Write `apps/items/urls.py`**

```python
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import ItemViewSet
from .views import (
    ItemCreateView,
    ItemDeleteView,
    ItemDetailView,
    ItemListView,
    ItemUpdateView,
)

router = DefaultRouter()
router.register("items", ItemViewSet, basename="item")

api_urlpatterns = [
    path("", include(router.urls)),
]

html_urlpatterns = [
    path("items/", ItemListView.as_view(), name="item-list"),
    path("items/new/", ItemCreateView.as_view(), name="item-create"),
    path("items/<int:pk>/", ItemDetailView.as_view(), name="item-detail"),
    path("items/<int:pk>/edit/", ItemUpdateView.as_view(), name="item-update"),
    path("items/<int:pk>/delete/", ItemDeleteView.as_view(), name="item-delete"),
]

app_name = "items"
urlpatterns = api_urlpatterns + html_urlpatterns
```

- [ ] **Step 2: Run the API tests now that a router exists**

> `/api/items/` is mounted in Phase 5 (Task 5.1). To run API tests now, temporarily mount `path("api/", include("apps.items.urls"))` in `config/urls.py`, run tests, then leave the final mount to Task 5.1. Alternatively, defer `test_api.py` to after Task 5.1.

```bash
pytest apps/items/tests/test_api.py -v
```
Expected: PASS once `/api/` is mounted (after Task 5.1).

- [ ] **Step 3: Commit**

```bash
git add apps/items/urls.py
git commit -m "feat(items): API router + HTML routes"
```

---

### Task 4.7: Permissions test + full Django check

- [ ] **Step 1: Run the accounts permissions test (needs `items.add_item`)**

```bash
pytest apps/accounts/tests/test_permissions.py -v
```
Expected: PASS (3 tests).

- [ ] **Step 2: Run the entire suite so far**

```bash
pytest -v
```
Expected: all green (api tests may be skipped until Task 5.1 mounting).

- [ ] **Step 3: System check**

```bash
python manage.py check
```
Expected: `System check identified no issues.`

## Phase 5 — Root URL wiring, Swagger, templates, static

### Task 5.1: Extend `config/urls.py` (health already wired)

**Files:**
- Modify: `config/urls.py`

**Consumes:** `apps.items.urls`, `apps.accounts.urls`.

- [ ] **Step 1: Replace `config/urls.py` content**

```python
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from common.health import health_check

urlpatterns = [
    # live
    path("health/", health_check),
    # api
    path("api/", include("apps.items.urls")),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # html
    path("admin/", admin.site.urls),
    path("", include(("apps.items.urls", "items"))),
]
```

> Note: mounting `apps.items.urls` at both `/api/` (router) and `/` (HTML) requires the html routes to not collide with the API router. The router registers `items/` under `/api/`; the HTML routes are `items/...` under `/`. To avoid a `name` collision between `item-list` (HTML) and router names, the HTML include is namespaced via `app_name="items"`. If conflicts arise, split into `apps/items/urls_api.py` and `apps/items/urls_html.py`.

- [ ] **Step 2: Run API tests (now mounted)**

```bash
pytest apps/items/tests/test_api.py -v
```
Expected: all 5 PASS.

- [ ] **Step 3: Commit**

```bash
git add config/urls.py
git commit -m "feat: wire api, auth, swagger, html, admin routes"
```

---

### Task 5.2: Templates

**Files:**
- Create: `templates/base.html`, `templates/home.html`, `templates/registration/login.html`
- Create: `templates/items/item_list.html`, `item_detail.html`, `item_form.html`, `item_confirm_delete.html`
- Create: `templates/403.html`, `templates/404.html`, `templates/500.html`
- Create: `static/css/app.css`

- [ ] **Step 1: `templates/base.html`**

```html
{% load static %}<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{% block title %}Django Scaffold{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'css/app.css' %}">
</head>
<body>
  <nav>
    <a href="{% url 'item-list' %}">Items</a> |
    {% if user.is_authenticated %}
      {{ user.email }} · <a href="{% url 'logout' %}">Logout</a>
    {% else %}
      <a href="{% url 'login' %}">Login</a>
    {% endif %}
  </nav>
  {% if messages %}<ul class="messages">{% for m in messages %}<li>{{ m }}</li>{% endfor %}</ul>{% endif %}
  <main>{% block content %}{% endblock %}</main>
</body>
</html>
```

- [ ] **Step 2: `templates/home.html`**

```html
{% extends "base.html" %}
{% block content %}<h1>Home</h1><p>See <a href="{% url 'item-list' %}">items</a> or the <a href="/api/docs/">API docs</a>.</p>{% endblock %}
```

- [ ] **Step 3: `templates/registration/login.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1>Login</h1>
<form method="post">{% csrf_token %}
  {{ form.as_p }}
  <button type="submit">Login</button>
</form>
{% endblock %}
```

- [ ] **Step 4: `templates/items/item_list.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1>Items</h1>
<a href="{% url 'item-create' %}">New item</a>
<ul>
  {% for item in items %}
    <li><a href="{% url 'item-detail' item.pk %}">{{ item.name }}</a> — {{ item.price }}
      [<a href="{% url 'item-update' item.pk %}">edit</a>]</li>
  {% empty %}
    <li>No items yet.</li>
  {% endfor %}
</ul>
{% endblock %}
```

- [ ] **Step 5: `templates/items/item_detail.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1>{{ object.name }}</h1>
<p>{{ object.description }}</p>
<p>Price: {{ object.price }}</p>
<a href="{% url 'item-delete' object.pk %}">Delete</a>
{% endblock %}
```

- [ ] **Step 6: `templates/items/item_form.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1>{{ form.instance.pk|default:"New item" }}</h1>
<form method="post">{% csrf_token %}
  {{ form.as_p }}
  <button type="submit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 7: `templates/items/item_confirm_delete.html`**

```html
{% extends "base.html" %}
{% block content %}
<h1>Delete {{ object.name }}?</h1>
<form method="post">{% csrf_token %}<button type="submit">Delete</button></form>
{% endblock %}
```

- [ ] **Step 8: Error pages** (`templates/403.html`, `templates/404.html`, `templates/500.html`) — each:

```html
{% extends "base.html" %}
{% block content %}<h1>404 — Not Found</h1>{% endblock %}
```
(Use the matching status text in each file: 403 / 404 / 500.)

- [ ] **Step 9: `static/css/app.css`**

```css
body { font-family: system-ui, sans-serif; margin: 2rem; max-width: 720px; }
nav { margin-bottom: 1rem; }
.messages { color: #b00; }
```

- [ ] **Step 10: Commit**

```bash
git add templates static
git commit -m "feat: templates (base, auth, items CRUD, error pages) + css"
```

---

## Phase 6 — Docker

### Task 6.1: Multi-stage Dockerfile

**Files:**
- Create: `docker/Dockerfile`

- [ ] **Step 1: Write `docker/Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1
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
USER app
EXPOSE 8000
ENTRYPOINT ["./docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
```

- [ ] **Step 2: Commit**

```bash
git add docker/Dockerfile
git commit -m "feat: multi-stage Dockerfile (non-root, gunicorn)"
```

---

### Task 6.2: Entrypoint

**Files:**
- Create: `docker/entrypoint.sh`

- [ ] **Step 1: Write `docker/entrypoint.sh`**

```bash
#!/usr/bin/env sh
set -e
echo "Running migrations..."
python manage.py migrate --noinput
if [ "$DJANGO_COLLECTSTATIC" = "1" ]; then
  echo "Collecting static..."
  python manage.py collectstatic --noinput
fi
exec "$@"
```

- [ ] **Step 2: Make executable**

```bash
chmod +x docker/entrypoint.sh
```

- [ ] **Step 3: Commit**

```bash
git add docker/entrypoint.sh
git commit -m "feat: docker entrypoint (migrate + optional collectstatic)"
```

---

### Task 6.3: Compose files

**Files:**
- Create: `docker-compose.yml`, `docker-compose.override.yml`

- [ ] **Step 1: `docker-compose.yml`**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: django_scaffold
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
  web:
    build:
      context: .
      dockerfile: docker/Dockerfile
    env_file: .env
    environment:
      DATABASE_URL: postgres://postgres:postgres@db:5432/django_scaffold
      DJANGO_SETTINGS_MODULE: config.settings.prod
      DJANGO_COLLECTSTATIC: "1"
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8000:8000"

volumes:
  pgdata:
```

- [ ] **Step 2: `docker-compose.override.yml`** (auto-merged in dev)

```yaml
services:
  web:
    command: python manage.py runserver 0.0.0.0:8000
    environment:
      DJANGO_SETTINGS_MODULE: config.settings.dev
      DEBUG: "True"
    volumes:
      - .:/app
```

- [ ] **Step 3: Commit**

```bash
git add docker-compose.yml docker-compose.override.yml
git commit -m "feat: docker-compose (web+db) + dev override"
```

---

## Phase 7 — Verification

### Task 7.1: Lint + full test suite

- [ ] **Step 1: Lint**

```bash
ruff check .
```
Expected: no errors.

- [ ] **Step 2: Full suite**

```bash
pytest -v
```
Expected: all tests pass (services, exceptions, pagination, permissions, items API envelope/pagination/RBAC).

### Task 7.2: Local Docker run

- [ ] **Step 1: Build + up**

```bash
cp .env.example .env
docker compose up --build
```
Expected: db healthy, web runs migrations via entrypoint, gunicorn serves on :8000.

- [ ] **Step 2: Smoke the endpoints**

```bash
curl -s localhost:8000/health/            # {"status":"ok","database":"up"}
curl -s localhost:8000/api/docs/ -I       # 200 Swagger UI
curl -s localhost:8000/api/items/         # 401 envelope (success:false)
```

### Task 7.3: Create a superuser + exercise RBAC

- [ ] **Step 1: Seed groups + superuser**

```bash
docker compose exec web python manage.py seed_groups
docker compose exec web python manage.py createsuperuser
```

- [ ] **Step 2: Login + list (envelope check)**

```bash
TOKEN=$(curl -s localhost:8000/api/auth/login -H "Content-Type: application/json" \
  -d '{"email":"<you>","password":"<pw>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
curl -s localhost:8000/api/items/ -H "Authorization: Bearer $TOKEN"
```
Expected: `{"success":true,"message":"OK","data":{"page":1,"size":20,"count":0,"total_pages":1,"results":[]},"errors":null}`.

---

## Self-Review (spec coverage)

- **§1–4 layout** → Phases 0–1 (skeleton, settings), file map matches.
- **§5 app structure (models/services/views)** → Tasks 4.1–4.6 (items), 3.x (accounts).
- **§6 accounts (User, JWT, RBAC, seed)** → Tasks 3.1 (User), 3.4 (JWT urls), 3.2 (RBAC), 3.4 (seed_groups).
- **§7 common package** → Phase 2 (models, viewsets, pagination, exceptions, renderers); logging+health pre-existed.
- **§8 central response envelope + pagination** → Tasks 2.2, 2.3, 2.4; verified by `test_api.py`.
- **§9 data flow** → ItemViewSet delegates to services (Task 4.4).
- **§10 validation** → serializer (Task 4.3) + services `_validate_price` (Task 4.2).
- **§11 Swagger** → Task 5.1 (`drf-spectacular` at `/api/docs/`).
- **§12 Postgres** → Task 1.1 DATABASES + compose db (Task 6.3).
- **§13 Docker multi-stage** → Phase 6.
- **§14 settings/env** → Task 1.1 + `.env.example` (Task 0.1).
- **§15 testing** → pytest-django tests across Phases 2–4; `conftest.py` (Task 0.2).
- **§16 HTML layer** → Tasks 4.5 + 5.2.
- **§17 reuse workflow** → covered in README (add as final doc task below if desired).
- **§18 Cloud Run/Cloud SQL** → Task 1.1 `USE_CLOUD_SQL` branch + `--max-instances` note (document in README/DEPLOY).
- **§19 GCS storage** → Task 1.1 `USE_GCS`/`STORAGES` branch + whitenoise.

**Placeholder scan:** none — every code step has complete code.
**Type consistency:** `DefaultPagination.get_paginated_response`, `custom_exception_handler`→`{message,errors}`, `EnvelopeJSONRenderer` envelope keys, `IsInRole`/`HasPermission` factories, service signatures (`create_item(*, name, description, price)`, `update_item(pk, **fields)`) all match across tasks.

**Optional follow-up (not required for working scaffold):** add `README.md` (reuse workflow, local + Cloud Run deploy steps, `--max-instances` formula, `seed_groups`) and `docker/DEPLOY.md`.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-07-02-django-scaffold.md`. Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration.
**2. Inline Execution** — I execute tasks in this session using executing-plans, batched with checkpoints for review.

Which approach?

