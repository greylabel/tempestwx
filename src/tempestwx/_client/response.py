"""Conversion of httpx2 responses and exceptions to SDK results and errors."""

from collections.abc import Callable
from typing import Any

import httpx2
from pydantic import ValidationError

from tempestwx._models import Model
from tempestwx.errors import (
    NetworkError,
    Request,
    RequestTimeoutError,
    Response,
    UnexpectedResponseError,
    _error_for_status,
)


def parse_object(response: httpx2.Response) -> dict[str, Any]:
    """Return the response's JSON object.

    Raises:
        HTTPError: If the response is an error or not a JSON object.
    """
    _raise_for_status(response)
    content = _json_object(response)
    if content is None:
        raise _unexpected(response, "expected a JSON object in the response body")
    if _reports_error(content):
        raise _unexpected(response, _error_message(response.status_code, content))
    return content


def parse_model[M: Model](model: type[M]) -> Callable[[httpx2.Response], M]:
    """Create a function that converts a response to the given model."""

    def parse(response: httpx2.Response) -> M:
        content = parse_object(response)
        try:
            return model(**content)
        except ValidationError as exc:
            # Leave out the values, which may include the station's location. The
            # original error would show them in tracebacks, so don't chain it.
            fields = ", ".join(
                ".".join(map(str, error["loc"])) for error in exc.errors()
            )
            problem = f"unexpected data for {model.__name__}: {fields}"
            raise _unexpected(response, problem) from None

    return parse


def parse_csv(response: httpx2.Response) -> str:
    """Return the response's CSV text.

    Raises:
        HTTPError: If the response is an error or not CSV.
    """
    _raise_for_status(response)
    if not response.headers.get("content-type", "").startswith("text/csv"):
        content = _json_object(response) or {}
        problem = "expected CSV in the response body"
        if _reports_error(content):
            problem = _error_message(response.status_code, content)
        raise _unexpected(response, problem)
    return response.text


def network_error(exc: httpx2.RequestError, request: httpx2.Request) -> NetworkError:
    """Convert an httpx2 exception raised while sending a request."""
    timed_out = isinstance(exc, httpx2.TimeoutException)
    error_cls = RequestTimeoutError if timed_out else NetworkError
    reason = str(exc) or type(exc).__name__
    return error_cls(f"Error in {request.url}: {reason}", _to_request(request))


def _raise_for_status(response: httpx2.Response) -> None:
    code = response.status_code
    if httpx2.codes.is_error(code):
        content = _json_object(response)
        raise _error_for_status(code)(
            _format(response, _error_message(code, content)),
            _to_request(response.request),
            _to_response(response),
        )
    if not httpx2.codes.is_success(code):
        problem = "expected a 2xx response (redirects are not followed)"
        raise _unexpected(response, problem)


def _reports_error(content: dict[str, Any]) -> bool:
    """Check for an error status in the body of a successful response.

    The API sends some errors, such as invalid forecast units, with HTTP 200 and
    a non-zero status_code. A SUCCESS message is trusted whatever the code.
    """
    status = content.get("status")
    if not isinstance(status, dict) or not status.get("status_code"):
        return False
    return not str(status.get("status_message", "")).startswith("SUCCESS")


def _error_message(code: int, content: dict[str, Any] | None) -> str:
    """Return the API's status message, or the reason phrase if there is none."""
    status = (content or {}).get("status")
    message = status.get("status_message") if isinstance(status, dict) else None
    if isinstance(message, str) and message.strip():
        return message
    return httpx2.codes.get_reason_phrase(code)


def _json_object(response: httpx2.Response) -> dict[str, Any] | None:
    try:
        content = response.json()
    except ValueError:
        return None
    return content if isinstance(content, dict) else None


def _unexpected(response: httpx2.Response, problem: str) -> UnexpectedResponseError:
    return UnexpectedResponseError(
        _format(response, problem),
        _to_request(response.request),
        _to_response(response),
    )


def _format(response: httpx2.Response, message: str) -> str:
    return f"Error in {response.url}: {response.status_code}: {message}"


def _to_request(request: httpx2.Request) -> Request:
    headers = {
        name: "***" if name.lower() == "authorization" else value
        for name, value in request.headers.items()
    }
    return Request(request.method, str(request.url), headers)


def _to_response(response: httpx2.Response) -> Response:
    return Response(
        url=str(response.url),
        headers=dict(response.headers),
        status_code=response.status_code,
        content=_json_object(response),
    )
