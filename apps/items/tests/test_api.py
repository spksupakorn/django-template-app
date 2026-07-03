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
