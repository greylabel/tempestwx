"""Tests for error mapping, unusable responses, and token redaction."""

import traceback
from typing import Any

import httpx2
import pytest

from tempestwx import Settings, Tempest, errors
from tempestwx.models import BetterForecast

from ..conftest import FakeApi

SECRET = "secret-token"


@pytest.mark.parametrize(
    ("code", "error_cls", "base_cls"),
    [
        (400, errors.BadRequestError, errors.ClientError),
        (401, errors.UnauthorisedError, errors.ClientError),
        (403, errors.ForbiddenError, errors.ClientError),
        (404, errors.NotFoundError, errors.ClientError),
        (418, errors.ClientError, errors.ClientError),
        (429, errors.TooManyRequestsError, errors.ClientError),
        (500, errors.InternalServerError, errors.ServerError),
        (502, errors.BadGatewayError, errors.ServerError),
        (503, errors.ServiceUnavailableError, errors.ServerError),
        (504, errors.GatewayTimeoutError, errors.ServerError),
        (599, errors.ServerError, errors.ServerError),
    ],
)
@pytest.mark.parametrize("method", ["stations", "obs_device_csv"])
def test_status_codes(
    api: FakeApi,
    method: str,
    code: int,
    error_cls: type[errors.HTTPError],
    base_cls: type[errors.HTTPError],
) -> None:
    api.reply = httpx2.Response(code, json={"status": {"status_message": "boom"}})
    with pytest.raises(errors.TempestError, match=f"{code}: boom") as exc_info:
        api.call(method, *([1] if method == "obs_device_csv" else []))
    error = exc_info.value
    assert type(error) is error_cls
    assert isinstance(error, base_cls)
    assert error.response.status_code == code
    assert error.response.content == {"status": {"status_message": "boom"}}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {}},
        {"json": ["a"]},
        {"json": {"status": "bad"}},
        {"json": {"status": None}},
        {"json": {"status": {"status_message": " "}}},
        {"text": "<html>"},
    ],
)
def test_malformed_error_body_uses_reason_phrase(
    api: FakeApi, kwargs: dict[str, Any]
) -> None:
    api.reply = httpx2.Response(500, **kwargs)
    with pytest.raises(errors.InternalServerError, match="500: Internal Server Error"):
        api.call("stations")


API_ERROR = {"status_code": 3, "status_message": "REQUEST_INPUT_ERROR invalid units"}


@pytest.mark.parametrize(
    ("code", "kwargs", "match"),
    [
        pytest.param(302, {"headers": {"location": "/x"}}, "2xx", id="redirect"),
        pytest.param(200, {"text": "<html>"}, "JSON object", id="html"),
        pytest.param(200, {"json": [1]}, "JSON object", id="list"),
        pytest.param(200, {}, "JSON object", id="empty"),
        pytest.param(200, {"json": {"status": API_ERROR}}, "invalid units", id="error"),
        pytest.param(
            200,
            {"json": {"stations": [{"name": "Home", "station_id": "private"}]}},
            r"StationSet: stations\.0\.station_id$",
            id="wrong-type",
        ),
    ],
)
def test_unexpected_responses(
    api: FakeApi, code: int, kwargs: dict[str, Any], match: str
) -> None:
    api.reply = httpx2.Response(code, **kwargs)
    with pytest.raises(errors.UnexpectedResponseError, match=match):
        api.call("stations")


def test_traceback_leaves_out_response_values(api: FakeApi) -> None:
    api.reply = httpx2.Response(200, json={"stations": [{"latitude": "private"}]})
    with pytest.raises(errors.UnexpectedResponseError) as exc_info:
        api.call("stations")
    trace = "".join(traceback.format_exception(exc_info.value))
    assert "latitude" in trace
    assert "private" not in trace


@pytest.mark.parametrize(
    ("body", "match"), [({}, "expected CSV"), ({"status": API_ERROR}, "invalid units")]
)
def test_csv_endpoint_rejects_json(
    api: FakeApi, body: dict[str, Any], match: str
) -> None:
    api.reply = httpx2.Response(200, json=body)
    with pytest.raises(errors.UnexpectedResponseError, match=match):
        api.call("obs_device_csv", 1)


@pytest.mark.parametrize(
    "status",
    [
        None,
        {"status_code": 0, "status_message": "SUCCESS"},
        {"status_code": 2, "status_message": "SUCCESS - no recent observations"},
    ],
)
def test_success_status_is_accepted(
    api: FakeApi, status: dict[str, Any] | None
) -> None:
    api.reply = httpx2.Response(200, json={"status": status})
    assert isinstance(api.call("forecast", 1), BetterForecast)


@pytest.mark.parametrize(
    ("cause", "error_cls"),
    [
        (httpx2.ReadTimeout("too slow"), errors.RequestTimeoutError),
        (httpx2.ConnectTimeout(""), errors.RequestTimeoutError),
        (httpx2.ConnectError("too slow"), errors.NetworkError),
    ],
)
def test_network_errors(
    api: FakeApi, cause: httpx2.RequestError, error_cls: type[errors.NetworkError]
) -> None:
    api.reply = cause
    with pytest.raises(errors.TempestError, match=r"too slow|ConnectTimeout") as info:
        api.call("stations")
    assert type(info.value) is error_cls
    assert info.value.__cause__ is cause
    assert info.value.request.url.endswith("/stations")
    assert SECRET not in repr(info.value.request)


def test_token_is_masked(api: FakeApi) -> None:
    api.reply = httpx2.Response(401)
    with pytest.raises(errors.UnauthorisedError) as exc_info:
        api.call("stations")
    assert api.requests[-1].headers["authorization"] == f"Bearer {SECRET}"
    assert exc_info.value.request.headers["authorization"] == "***"

    settings = Settings(token=SECRET)
    with Tempest(settings=settings) as client:
        assert repr(client) == "Tempest(token='***')"
    assert SECRET not in repr(settings)
