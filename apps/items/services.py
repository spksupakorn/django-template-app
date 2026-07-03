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
