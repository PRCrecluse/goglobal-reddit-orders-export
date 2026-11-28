"""The GoGlobal JSON envelope and authenticated HTTP transport."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ORIGIN = "https://www.goglobal.to"

class APIError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        return None

def data_from(envelope):
    if not isinstance(envelope, dict) or envelope.get("success") is not True or "data" not in envelope:
        raise APIError("GoGlobal did not return a successful JSON envelope")
    return envelope["data"]

def request(path, key, payload=None):
    values = {"Accept": "application/json", "Authorization": f"Bearer {key}"}
    body = None
    if payload is not None:
        values["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    req = Request(ORIGIN + path, headers=values, data=body)
    try:
        with build_opener(NoRedirect()).open(req, timeout=30) as response:
            return data_from(json.load(response))
    except HTTPError as error:
        raise APIError(f"GoGlobal HTTP {error.code}") from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise APIError("GoGlobal request failed or returned invalid JSON") from None
