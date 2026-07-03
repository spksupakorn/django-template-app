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
