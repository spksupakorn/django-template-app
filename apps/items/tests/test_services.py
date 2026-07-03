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
