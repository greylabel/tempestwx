"""Error handling utilities for API responses.

This module provides functions to parse error messages from API responses
and raise appropriate exceptions based on HTTP status codes. It integrates
with the decorator chain to handle error responses before processing.
"""

from typing import Any

from httpx2 import codes

from tempestwx._http import Request, Response, UnexpectedResponseError
from tempestwx._http.error import get_error

error_format = "Error in {url}: {code}: {msg}"


def parse_error_message(response: Response) -> str:
    """Extract error status message from response content.

    Attempts to retrieve a descriptive error message from the response's
    JSON content. Falls back to the standard reason phrase for the status
    code if the content doesn't have the expected structure.

    Args:
        response: The HTTP response object containing error information.

    Returns:
        A string describing the error. Either the status_message from the
        response content, or the reason phrase (e.g., "Not Found").
    """
    status = (response.content or {}).get("status")
    message = status.get("status_message") if isinstance(status, dict) else None
    if isinstance(message, str) and message.strip():
        return message
    return codes.get_reason_phrase(response.status_code)


def _reports_error(content: dict[str, Any]) -> bool:
    """Check for an error status in the body of a successful response.

    The API sends some errors, such as invalid forecast units, with HTTP 200 and
    a non-zero status_code. A SUCCESS message is trusted whatever the code.
    """
    status = content.get("status")
    if not isinstance(status, dict) or not status.get("status_code"):
        return False
    return not str(status.get("status_message", "")).startswith("SUCCESS")


def handle_errors(request: Request, response: Response) -> None:
    """Parse response and raise appropriate exception if an error occurred.

    Checks the response status code and raises a specific exception class
    if it indicates an error (4xx or 5xx). Any other response must be a 2xx
    with a JSON object body. The exception includes the request URL, status
    code, and a descriptive error message.

    Args:
        request: The original HTTP request that was sent.
        response: The HTTP response received from the API.

    Raises:
        HTTPError subclass: Appropriate exception based on status code
            (e.g., BadRequestError, UnauthorisedError, NotFoundError).
        UnexpectedResponseError: If the response is a redirect, its body is
            not a JSON object, or its body reports an error despite a 2xx code.
    """
    if codes.is_error(response.status_code):
        error_str = error_format.format(
            url=response.url,
            code=response.status_code,
            msg=parse_error_message(response),
        )
        error_cls = get_error(response.status_code)
        raise error_cls(error_str, request=request, response=response)

    if not codes.is_success(response.status_code):
        problem = "expected a 2xx response (redirects are not followed)"
    elif response.content is None:
        problem = "expected a JSON object in the response body"
    elif _reports_error(response.content):
        problem = parse_error_message(response)
    else:
        return
    raise UnexpectedResponseError(
        error_format.format(url=response.url, code=response.status_code, msg=problem),
        request=request,
        response=response,
    )
