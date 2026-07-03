"""HTML (session-auth) URL routes for the items app.

URL names here (``item-list`` etc.) are bare (no app namespace) so the
class-based views' ``reverse_lazy("item-list")`` and the template
``{% url 'item-list' %}`` tags resolve without a namespace prefix.

The API (DRF router) lives in :mod:`apps.items.urls_api` and is mounted under
``/api/`` with its own namespace to avoid colliding on the ``item-list`` name.
"""
from django.urls import path

from .views import (
    ItemCreateView,
    ItemDeleteView,
    ItemDetailView,
    ItemListView,
    ItemUpdateView,
)

urlpatterns = [
    path("items/", ItemListView.as_view(), name="item-list"),
    path("items/new/", ItemCreateView.as_view(), name="item-create"),
    path("items/<int:pk>/", ItemDetailView.as_view(), name="item-detail"),
    path("items/<int:pk>/edit/", ItemUpdateView.as_view(), name="item-update"),
    path("items/<int:pk>/delete/", ItemDeleteView.as_view(), name="item-delete"),
]
