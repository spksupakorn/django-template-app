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
    assert resp.data["message"] == "nope"
    assert resp.data["errors"] == {"detail": ["nope"]}


def test_unhandled_returns_500():
    resp = custom_exception_handler(RuntimeError("boom"), _ctx())
    assert resp.status_code == 500
    assert resp.data["message"] == "Internal server error."
