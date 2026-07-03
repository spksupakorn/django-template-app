"""Lightweight health-check endpoint for load balancers / uptime checks.

Returns ``200`` when the app and database are reachable, ``503`` otherwise.
No authentication — intended to be public so Cloud Run / load balancers can
probe it.

Wired in ``config/urls.py``::

    from common.health import health_check
    urlpatterns = [path("health/", health_check), ...]

See spec §20 (scale-readiness: health check — applied now).
"""

from django.db import connections
from django.http import JsonResponse


def health_check(request):
    """Return service + database health as JSON."""
    db_ok = True
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        db_ok = False

    return JsonResponse(
        {
            "status": "ok" if db_ok else "degraded",
            "database": "up" if db_ok else "down",
        },
        status=200 if db_ok else 503,
    )
