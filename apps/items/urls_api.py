"""API (DRF router) URL routes for the items app.

Mounted under ``/api/`` (namespaced ``api``) in :mod:`config.urls`. Kept
separate from the HTML routes in :mod:`apps.items.urls` so the router's
``item-list``/``item-detail`` names do not collide with the HTML route names.
"""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import ItemViewSet

router = DefaultRouter()
router.register("items", ItemViewSet, basename="item")

urlpatterns = [
    path("", include(router.urls)),
]
