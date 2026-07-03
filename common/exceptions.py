import logging

from rest_framework import status
from rest_framework.exceptions import APIException, AuthenticationFailed, NotAuthenticated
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
            # Missing/invalid credentials → 401, not DRF's 403 fallback (which
            # is used when the authenticator exposes no WWW-Authenticate header).
            if isinstance(exc, AuthenticationFailed | NotAuthenticated):
                response.status_code = status.HTTP_401_UNAUTHORIZED
        else:
            response.data = {"message": "Error", "errors": {"detail": [str(response.data)]}}
        return response

    logger.exception("Unhandled exception", exc_info=exc)
    return Response(
        {"message": "Internal server error.", "errors": {"detail": ["Internal server error."]}},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
