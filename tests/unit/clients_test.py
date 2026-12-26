"""Tests for the endpoints, request building, and lifecycle of both clients."""

import asyncio
import inspect
from typing import Any

import httpx2
import pytest

from tempestwx import AsyncTempest, Settings, Tempest, __version__, models

from ..conftest import FakeApi

TODAY = {"day_offset": "0"}
RANGE = {"time_start": 1, "time_end": 2}
RANGE_SENT = {"time_start": "1", "time_end": "2"}


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "path", "params", "model"),
    [
        ("stations", (), {}, "stations", {}, models.StationSet),
        ("station", (7,), {}, "stations/7", {}, models.StationSet),
        ("stats", (7,), {}, "stats/station/7", {}, models.StatsSet),
        (
            "obs_station_latest",
            (7,),
            {},
            "observations/station/7",
            {},
            models.StationObservationLatest,
        ),
        *[
            ("obs_device", (7,), kwargs, "observations/device/7", sent, result)
            for kwargs, sent, result in (
                ({}, TODAY, models.DeviceObservation),
                ({"day_offset": 3}, {"day_offset": "3"}, models.DeviceObservation),
                (RANGE, RANGE_SENT, models.DeviceObservation),
            )
        ],
        (
            "obs_device_latest",
            (7,),
            {},
            "observations/device/7",
            {},
            models.DeviceObservation,
        ),
    ],
)
def test_endpoints(
    api: FakeApi,
    *,
    method: str,
    args: tuple[int, ...],
    kwargs: dict[str, int],
    path: str,
    params: dict[str, str],
    model: type,
) -> None:
    assert isinstance(api.call(method, *args, **kwargs), model)
    (request,) = api.requests
    assert request.method == "GET"
    assert request.url.path == f"/swd/rest/{path}"
    assert api.params == params
    assert request.headers["authorization"] == "Bearer secret-token"


def test_forecast(api: FakeApi) -> None:
    station = {"station_id": 7, "is_station_online": True}
    api.reply = httpx2.Response(200, json={"station": station})
    forecast = api.call("forecast", 7)
    assert isinstance(forecast, models.BetterForecast)
    assert forecast.station is not None
    assert forecast.station.station_id == 7
    assert api.requests[-1].url.path == "/swd/rest/better_forecast"
    assert api.params["station_id"] == "7"


def test_obs_station(api: FakeApi) -> None:
    api.reply = httpx2.Response(200, json={"ob_fields": ["timestamp"], "obs": [[5]]})
    observation = api.call("obs_station", 7, start_time=1, end_time=2, bucket=30)
    assert observation.rows()[0].timestamp == 5
    assert api.requests[-1].url.path == "/swd/rest/observations/stn/7"
    assert api.params.items() >= {**RANGE_SENT, "bucket": "30"}.items()


@pytest.mark.parametrize(
    ("kwargs", "sent"), [({}, TODAY), ({"day_offset": 1}, {"day_offset": "1"})]
)
def test_obs_device_csv(
    api: FakeApi, kwargs: dict[str, int], sent: dict[str, str]
) -> None:
    csv = '"device_id","type"\n1,"obs_st",\n'
    headers = {"content-type": "text/csv;charset=utf-8"}
    api.reply = httpx2.Response(200, text=csv, headers=headers)
    assert api.call("obs_device_csv", 7, **kwargs) == csv
    assert api.params == {**sent, "format": "csv"}


def test_get(api: FakeApi) -> None:
    api.reply = httpx2.Response(200, json={"new": 1})
    assert api.call("get", "/new/endpoint", {"a": 1, "b": None}) == {"new": 1}
    assert str(api.requests[-1].url).endswith("/swd/rest/new/endpoint?a=1")


def test_get_never_sends_the_token_to_another_host(api: FakeApi) -> None:
    with pytest.raises(ValueError, match="relative"):
        api.call("get", "https://example.test/")
    api.call("get", "//example.test/")
    assert api.requests[-1].url.host == "swd.weatherflow.com"


@pytest.mark.parametrize(
    ("method", "kwargs"),
    [
        *[
            (method, {"station_id": 0})
            for method in (
                "station",
                "forecast",
                "stats",
                "obs_station",
                "obs_station_latest",
            )
        ],
        ("obs_station", {"station_id": 1, "start_time": 0}),
        ("obs_station", {"station_id": 1, "start_time": 2, "end_time": 1}),
        ("obs_station", {"station_id": 1, "end_time": 1}),
        ("obs_device_latest", {"device_id": 0}),
        *[
            (method, kwargs)
            for method in ("obs_device", "obs_device_csv")
            for kwargs in (
                {"device_id": 0},
                {"device_id": 1, "day_offset": -1},
                {"device_id": 1, "time_start": 1},
                {"device_id": 1, "time_end": 1},
                {"device_id": 1, "time_start": 2, "time_end": 1},
                {"device_id": 1, "day_offset": 0, **RANGE},
            )
        ],
    ],
)
def test_invalid_arguments_raise_before_sending(
    api: FakeApi, method: str, kwargs: dict[str, int]
) -> None:
    with pytest.raises(ValueError, match=r"station_id|device_id|day_offset|time"):
        api.call(method, **kwargs)
    assert api.requests == []


def test_custom_api_uri(api: FakeApi) -> None:
    api.settings = Settings(token="t", api_uri="http://localhost:8080/api")
    api.call("stations")
    assert str(api.requests[-1].url) == "http://localhost:8080/api/stations"


def test_both_clients_have_the_same_methods() -> None:
    def methods(cls: type) -> dict[str, list[inspect.Parameter]]:
        return {
            name: list(inspect.signature(function).parameters.values())
            for name, function in inspect.getmembers(cls, inspect.isfunction)
            if not name.startswith("_") and name not in {"close", "aclose"}
        }

    assert methods(Tempest) == methods(AsyncTempest)


def test_created_client_uses_settings() -> None:
    with Tempest(settings=Settings(token="t", timeout=12)) as client:
        assert client._http.timeout == httpx2.Timeout(12)
        assert client._http.headers["user-agent"] == f"tempestwx/{__version__}"


def test_client_closes_only_the_http_client_it_created() -> None:
    with Tempest(token="t") as client:
        assert not client._http.is_closed
    assert client._http.is_closed

    with httpx2.Client() as http:
        Tempest(token="t", http_client=http).close()
        assert not http.is_closed


def test_async_client_closes_only_the_http_client_it_created() -> None:
    async def run() -> None:
        async with AsyncTempest(token="t") as client:
            assert not client._http.is_closed
        assert client._http.is_closed

        async with httpx2.AsyncClient() as http:
            await AsyncTempest(token="t", http_client=http).aclose()
            assert not http.is_closed

    asyncio.run(run())


@pytest.mark.asyncio
async def test_concurrent_calls() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(0)
        station_id = int(request.url.path.rsplit("/", 1)[1])
        body: dict[str, Any] = {"stations": [{"station_id": station_id}]}
        return httpx2.Response(200, json=body)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        client = AsyncTempest(token="t", http_client=http)
        results = await asyncio.gather(*(client.station(n) for n in range(1, 6)))
    ids = [result.stations[0].station_id for result in results if result.stations]
    assert ids == [1, 2, 3, 4, 5]
