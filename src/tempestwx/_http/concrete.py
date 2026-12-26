"""Concrete HTTP transport implementations using httpx2.

This module provides synchronous and asynchronous transport implementations
that wrap httpx2 clients. Both transports:

- Convert Request dataclasses to httpx2 request parameters
- Execute HTTP requests via httpx2.Client or httpx2.AsyncClient
- Parse JSON responses automatically
- Wrap results in Response dataclasses

Note:
    When using the high-level :class:`tempestwx.Tempest` client, transports are
    managed automatically via context managers or explicit close() calls. Direct
    use of these transport classes requires manual resource management.

Warning:
    If instantiating these transports directly (not through the Tempest client),
    the underlying httpx2 clients must be closed manually via transport.close()
    or await transport.close() to prevent resource leaks.
"""

from __future__ import annotations

from typing import Any

from httpx2 import AsyncClient, Client
from httpx2 import Response as HTTPXResponse

from .base import Request, Response, Transport


def try_parse_json(response: HTTPXResponse) -> dict[str, Any] | None:
    """Parse JSON content from httpx2 response, returning None if unusable.

    Args:
        response: The httpx2 Response object.

    Returns:
        Parsed JSON as a dictionary, or None if the body is not valid JSON or
        is not a JSON object.
    """
    try:
        content = response.json()
    except ValueError:
        return None
    return content if isinstance(content, dict) else None


def _request_kwargs(request: Request) -> dict[str, Any]:
    """Convert a Request into keyword arguments for ``httpx2`` ``request()``."""
    return {
        "method": request.method,
        "url": request.url,
        "params": request.params,
        "headers": request.headers,
        "data": request.data,
        "json": request.json,
        "content": request.content,
    }


def _to_response(response: HTTPXResponse) -> Response:
    """Wrap an httpx2 Response in the transport-agnostic Response dataclass."""
    return Response(
        url=str(response.url),
        headers=dict(response.headers),
        status_code=response.status_code,
        content=try_parse_json(response),
    )


class SyncTransport(Transport):
    """Send requests synchronously.

    Note:
        When used via :class:`tempestwx.Tempest`, the transport is closed
        automatically. Direct instantiation requires manual cleanup.

    Warning:
        If instantiating directly, the underlying httpx2 client is *not* closed
        automatically. Use :code:`transport.close()` to close it, particularly
        if multiple transports are instantiated.

    Args:
        client: :class:`httpx2.Client` to use when sending requests.
    """

    def __init__(self, client: Client | None = None) -> None:
        self.client = client or Client()

    def send(self, request: Request) -> Response:
        """Send request synchronously with :class:`httpx2.Client`.

        Args:
            request: The request to send.

        Returns:
            Response with parsed JSON content.
        """
        return _to_response(self.client.request(**_request_kwargs(request)))

    @property
    def is_async(self) -> bool:
        """Transport asynchronicity, always :class:`False`."""
        return False

    def close(self) -> None:
        """Close the underlying synchronous client."""
        self.client.close()


class AsyncTransport(Transport):
    """Send requests asynchronously.

    Note:
        When used via :class:`tempestwx.Tempest`, the transport is closed
        automatically. Direct instantiation requires manual cleanup.

    Warning:
        If instantiating directly, the underlying httpx2 client is **not** closed
        automatically. Use :code:`await transport.close()` to close it,
        particularly if multiple transports are instantiated.

    Args:
        client: :class:`httpx2.AsyncClient` to use when sending requests.
    """

    def __init__(self, client: AsyncClient | None = None) -> None:
        self.client = client or AsyncClient()

    async def send(self, request: Request) -> Response:
        """Send request asynchronously with :class:`httpx2.AsyncClient`.

        Args:
            request: The request to send.

        Returns:
            Response with parsed JSON content.
        """
        return _to_response(await self.client.request(**_request_kwargs(request)))

    @property
    def is_async(self) -> bool:
        """Transport asynchronicity, always :class:`True`."""
        return True

    async def close(self) -> None:
        """Close the underlying asynchronous client."""
        await self.client.aclose()
