"""Root URL configuration.

Mounts:
  health/                    — liveness/readiness probe
  api/                       — DRF items router (namespace ``api``)
  api/auth/                  — JWT login/refresh/verify + /me (namespace ``accounts``)
  api/schema/ api/docs/ api/redoc/ — OpenAPI schema + Swagger/Redoc UI
  admin/                     — Django admin
  /                          — session auth (login/logout) + items HTML CRUD + home

The API router and the items HTML routes are split across
:mod:`apps.items.urls_api` and :mod:`apps.items.urls` to avoid URL-name
collisions (both otherwise register ``item-list``).
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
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
    path("api/", include(("apps.items.urls_api", "items"), namespace="api")),
    path("api/auth/", include(("apps.accounts.urls", "accounts"))),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # html
    path("admin/", admin.site.urls),
    path("", include("django.contrib.auth.urls")),
    path("", include("apps.items.urls")),
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
]
