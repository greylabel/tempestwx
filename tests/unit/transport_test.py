"""Tests for the httpx2-backed transports, using httpx2's built-in MockTransport."""

from __future__ import annotations

import httpx2
import pytest

from tempestwx import Tempest
from tempestwx._http import (
    AsyncTransport,
    BadGatewayError,
    ClientError,
    Request,
    ServerError,
    SyncTransport,
)


def _handler(request: httpx2.Request) -> httpx2.Response:
    """Route mock responses by path."""
    if request.url.path == "/json":
        return httpx2.Response(
            200, json={"q": request.url.params.get("q")}, headers={"x-test": "1"}
        )
    return httpx2.Response(200, text="not json")


def _sync_transport() -> SyncTransport:
    return SyncTransport(httpx2.Client(transport=httpx2.MockTransport(_handler)))


def _async_transport() -> AsyncTransport:
    return AsyncTransport(httpx2.AsyncClient(transport=httpx2.MockTransport(_handler)))


def test_sync_send_maps_response() -> None:
    transport = _sync_transport()
    try:
        response = transport.send(
            Request(method="GET", url="https://x.test/json", params={"q": "a"})
        )
    finally:
        transport.close()
    assert response.status_code == 200
    assert response.url == "https://x.test/json?q=a"
    assert response.headers["x-test"] == "1"
    assert response.content == {"q": "a"}


@pytest.mark.asyncio
async def test_async_send_maps_response() -> None:
    transport = _async_transport()
    try:
        response = await transport.send(
            Request(method="GET", url="https://x.test/json", params={"q": "b"})
        )
    finally:
        await transport.close()
    assert response.status_code == 200
    assert response.content == {"q": "b"}


def test_non_json_body_gives_none_content() -> None:
    transport = _sync_transport()
    try:
        response = transport.send(Request(method="GET", url="https://x.test/text"))
    finally:
        transport.close()
    assert response.content is None


@pytest.mark.parametrize(
    ("code", "error_cls"),
    [(502, BadGatewayError), (599, ServerError), (418, ClientError)],
)
def test_error_status_maps_to_exception(code: int, error_cls: type[Exception]) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(code, json={"status": {"status_message": "boom"}})

    transport = SyncTransport(httpx2.Client(transport=httpx2.MockTransport(handler)))
    try:
        client = Tempest(token="t", transport=transport)
        with pytest.raises(error_cls, match="boom"):
            client.stations()
    finally:
        transport.close()


def test_bad_gateway_is_server_error() -> None:
    assert issubclass(BadGatewayError, ServerError)
    assert not issubclass(BadGatewayError, ClientError)


@pytest.mark.asyncio
async def test_async_client_creates_only_async_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression: asynchronous=True used to create and leak a SyncTransport."""
    created: list[str] = []
    real_sync_init = SyncTransport.__init__

    def tracking_init(self: SyncTransport, *args: object, **kwargs: object) -> None:
        created.append("sync")
        real_sync_init(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(SyncTransport, "__init__", tracking_init)
    async with Tempest(token="t", asynchronous=True) as client:
        assert isinstance(client.transport, AsyncTransport)
        assert client._owns_transport is True
    assert created == []
