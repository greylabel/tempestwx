"""Tests for error mapping, unusable responses, and token redaction."""

from __future__ import annotations

from typing import Any

import httpx2
import pytest

from tempestwx import Settings, Tempest
from tempestwx._auth.token import Token
from tempestwx._http import (
    AsyncTransport,
    ClientError,
    GatewayTimeoutError,
    HTTPError,
    InternalServerError,
    ServerError,
    ServiceUnavailableError,
    SyncTransport,
    UnauthorisedError,
    UnexpectedResponseError,
)

SECRET = "secret-token"


def _call_sync(response: httpx2.Response) -> Any:
    mock = httpx2.MockTransport(lambda _: response)
    with httpx2.Client(transport=mock) as http:
        return Tempest(token=SECRET, transport=SyncTransport(http)).stations()


async def _call_async(response: httpx2.Response) -> Any:
    mock = httpx2.MockTransport(lambda _: response)
    async with httpx2.AsyncClient(transport=mock) as http:
        return await Tempest(token=SECRET, transport=AsyncTransport(http)).stations()


@pytest.mark.parametrize(
    ("code", "error_cls"),
    [(503, ServiceUnavailableError), (504, GatewayTimeoutError)],
)
def test_unavailable_and_timeout_are_server_errors(
    code: int, error_cls: type[HTTPError]
) -> None:
    with pytest.raises(ServerError) as exc_info:
        _call_sync(httpx2.Response(code))
    assert type(exc_info.value) is error_cls
    assert not isinstance(exc_info.value, ClientError)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["a"],
        {"status": "bad"},
        {"status": None},
        {"status": {}},
        {"status": {"status_message": None}},
        {"status": {"status_message": " "}},
    ],
)
def test_malformed_error_body_uses_reason_phrase(body: Any) -> None:
    with pytest.raises(InternalServerError, match="500: Internal Server Error"):
        _call_sync(httpx2.Response(500, json=body))


def test_html_error_body_uses_reason_phrase() -> None:
    with pytest.raises(InternalServerError, match="500: Internal Server Error"):
        _call_sync(httpx2.Response(500, text="<html>"))


UNEXPECTED = [
    pytest.param(302, {"headers": {"location": "https://x.test/"}}, "2xx", id="302"),
    pytest.param(200, {"text": "<html>"}, "JSON object", id="html"),
    pytest.param(200, {"json": [1]}, "JSON object", id="list"),
    pytest.param(200, {}, "JSON object", id="empty"),
]


@pytest.mark.parametrize(("code", "kwargs", "match"), UNEXPECTED)
def test_unexpected_response_raises_sync(
    code: int, kwargs: dict[str, Any], match: str
) -> None:
    with pytest.raises(UnexpectedResponseError, match=match):
        _call_sync(httpx2.Response(code, **kwargs))


@pytest.mark.asyncio
@pytest.mark.parametrize(("code", "kwargs", "match"), UNEXPECTED)
async def test_unexpected_response_raises_async(
    code: int, kwargs: dict[str, Any], match: str
) -> None:
    with pytest.raises(UnexpectedResponseError, match=match):
        await _call_async(httpx2.Response(code, **kwargs))


def test_exception_request_hides_token() -> None:
    with pytest.raises(UnauthorisedError) as exc_info:
        _call_sync(httpx2.Response(401))
    request = exc_info.value.request
    assert request.headers is not None
    assert request.headers["Authorization"] == "***"
    assert request.headers["Content-Type"] == "application/json"
    assert SECRET not in repr(request)


def test_repr_hides_token() -> None:
    with Tempest(token=SECRET) as client:
        assert "token='***'" in repr(client)
        assert SECRET not in repr(client)
    assert SECRET not in repr(Settings(token=SECRET))
    assert repr(Token({"access_token": SECRET})) == "Token(access_token='***')"
