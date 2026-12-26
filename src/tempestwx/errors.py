"""Exceptions raised by the Tempest clients.

Every exception the SDK raises for a failed API call derives from
:class:`TempestError`. Invalid arguments raise :class:`ValueError` instead, before
any request is sent.

- TempestError
  - NetworkError: No usable response was received
    - RequestTimeoutError
  - HTTPError: The API responded, but not with usable data
    - ClientError (4xx)
      - BadRequestError (400)
      - UnauthorisedError (401)
      - ForbiddenError (403)
      - NotFoundError (404)
      - TooManyRequestsError (429)
    - ServerError (5xx)
      - InternalServerError (500)
      - BadGatewayError (502)
      - ServiceUnavailableError (503)
      - GatewayTimeoutError (504)
    - UnexpectedResponseError
"""

from dataclasses import dataclass
from typing import Any

from httpx2 import codes


@dataclass(frozen=True)
class Request:
    """The request that failed.

    Attributes:
        method: HTTP method.
        url: Full URL, including query parameters.
        headers: Request headers, with the access token masked.
    """

    method: str
    url: str
    headers: dict[str, str]


@dataclass(frozen=True)
class Response:
    """The response that caused an error.

    Attributes:
        url: Final URL after any redirects.
        headers: Response headers.
        status_code: HTTP status code.
        content: Parsed JSON object, or None if the body is not a JSON object.
    """

    url: str
    headers: dict[str, str]
    status_code: int
    content: dict[str, Any] | None


class TempestError(Exception):
    """Base class for all errors raised for a failed API call."""

    def __init__(self, message: str, request: Request) -> None:
        """Store the request that failed."""
        super().__init__(message)
        self.request = request


class NetworkError(TempestError):
    """No usable response was received, for example because the connection failed.

    The original httpx2 exception is available as ``__cause__``.
    """


class RequestTimeoutError(NetworkError):
    """The request timed out."""


class HTTPError(TempestError):
    """The API responded, but not with usable data."""

    def __init__(self, message: str, request: Request, response: Response) -> None:
        """Store the request that failed and its response."""
        super().__init__(message, request)
        self.response = response


class ClientError(HTTPError):
    """4xx - Base client error."""


class ServerError(HTTPError):
    """5xx - Base server error."""


class BadRequestError(ClientError):
    """400 - The API rejected the request parameters."""


class UnauthorisedError(ClientError):
    """401 - The access token is missing, invalid, or not valid for the resource."""


class ForbiddenError(ClientError):
    """403 - The API refused to fulfill the request."""


class NotFoundError(ClientError):
    """404 - The resource does not exist.

    The API also responds this way to requests for the observations and statistics
    of stations that the access token can't read.
    """


class TooManyRequestsError(ClientError):
    """429 - Rate limiting has been applied."""


class InternalServerError(ServerError):
    """500 - Internal server error."""


class BadGatewayError(ServerError):
    """502 - The gateway received an invalid response from an upstream server."""


class ServiceUnavailableError(ServerError):
    """503 - The server is temporarily unable to handle the request."""


class GatewayTimeoutError(ServerError):
    """504 - The gateway did not receive a timely response from an upstream server."""


class UnexpectedResponseError(HTTPError):
    """The response has no error status, but can't be used either.

    Raised for redirects, which are not followed by default, and for successful
    responses that report an error in the body or don't have the expected format.
    """


_ERRORS: dict[int, type[HTTPError]] = {
    400: BadRequestError,
    401: UnauthorisedError,
    403: ForbiddenError,
    404: NotFoundError,
    429: TooManyRequestsError,
    500: InternalServerError,
    502: BadGatewayError,
    503: ServiceUnavailableError,
    504: GatewayTimeoutError,
}


def _error_for_status(code: int) -> type[HTTPError]:
    """Return the exception class for a 4xx or 5xx status code."""
    fallback = ClientError if codes.is_client_error(code) else ServerError
    return _ERRORS.get(code, fallback)


__all__ = [
    "BadGatewayError",
    "BadRequestError",
    "ClientError",
    "ForbiddenError",
    "GatewayTimeoutError",
    "HTTPError",
    "InternalServerError",
    "NetworkError",
    "NotFoundError",
    "Request",
    "RequestTimeoutError",
    "Response",
    "ServerError",
    "ServiceUnavailableError",
    "TempestError",
    "TooManyRequestsError",
    "UnauthorisedError",
    "UnexpectedResponseError",
]
