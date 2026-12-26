"""Tests for unit, bucket, and field parameters sent to the API."""

from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from tempestwx import Settings, Tempest, UnitsOverrides, load_settings
from tempestwx._http import SyncTransport, UnexpectedResponseError
from tempestwx._models import BetterForecast
from tempestwx._models.device import DeviceType
from tempestwx._models.units_default import Bucket, Icon, UnitsPrecip, UnitsTemp

IMPERIAL = {
    "units_temp": "f",
    "units_wind": "mph",
    "units_pressure": "inhg",
    "units_precip": "in",
    "units_distance": "mi",
}
METRIC = {
    "units_temp": "c",
    "units_wind": "mps",
    "units_pressure": "mb",
    "units_precip": "mm",
    "units_distance": "km",
}

type Call = Callable[..., Any]


def _query(
    method: str, settings: Settings | None = None, /, **kwargs: Any
) -> dict[str, str]:
    """Call an endpoint and return the query parameters that were sent."""
    sent: dict[str, str] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.update(request.url.params)
        return httpx2.Response(200, json={})

    with httpx2.Client(transport=httpx2.MockTransport(handler)) as http:
        client = Tempest(
            settings=settings or Settings(token="t"), transport=SyncTransport(http)
        )
        call: Call = getattr(client, method)
        call(1, **kwargs)
    return sent


@pytest.mark.parametrize("method", ["forecast", "obs_station"])
def test_units_default_to_metric(method: str) -> None:
    assert _query(method).items() >= METRIC.items()


@pytest.mark.parametrize("method", ["forecast", "obs_station"])
def test_units_come_from_settings(method: str) -> None:
    settings = Settings(token="t").with_overrides(
        units_overrides=UnitsOverrides(
            temp=UnitsTemp.f,
            wind="mph",
            pressure="inhg",
            precip=UnitsPrecip.in_,
            distance="mi",
            bucket=Bucket.THIRTY,
        )
    )
    query = _query(method, settings)
    assert query.items() >= IMPERIAL.items()
    if method == "obs_station":
        assert query["bucket"] == "30"


@pytest.mark.parametrize("method", ["forecast", "obs_station"])
def test_units_come_from_environment(
    method: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_TEMPERATURE", "f")
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_PRECIP", "in")
    query = _query(method, load_settings().with_overrides(token="t"))
    assert (query["units_temp"], query["units_precip"]) == ("f", "in")


@pytest.mark.parametrize("method", ["forecast", "obs_station"])
def test_unit_arguments_override_settings(method: str) -> None:
    settings = Settings(token="t").with_overrides(
        units_overrides=UnitsOverrides(temp=UnitsTemp.f)
    )
    assert _query(method, settings, units_temp="C")["units_temp"] == "c"
    assert _query(method, None, **IMPERIAL).items() >= IMPERIAL.items()


@pytest.mark.parametrize("method", ["forecast", "obs_station"])
def test_invalid_unit_raises_value_error(method: str) -> None:
    with pytest.raises(ValueError, match="Invalid units_temp: 'kelvin'"):
        _query(method, units_temp="kelvin")


def test_invalid_bucket_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Invalid bucket: 7"):
        _query("obs_station", bucket=7)


def test_obs_fields_uses_the_parameter_the_api_reads() -> None:
    query = _query("obs_station", obs_fields="air_temp, wind_avg")
    assert query["ob_fields"] == "air_temp,wind_avg"
    assert "ob_fields" not in _query("obs_station")


def _forecast(body: dict[str, Any]) -> Any:
    mock = httpx2.MockTransport(lambda _: httpx2.Response(200, json=body))
    with httpx2.Client(transport=mock) as http:
        return Tempest(token="t", transport=SyncTransport(http)).forecast(1)


def test_error_reported_with_http_200_raises() -> None:
    status = {"status_code": 3, "status_message": "REQUEST_INPUT_ERROR invalid units"}
    with pytest.raises(UnexpectedResponseError, match="invalid units"):
        _forecast({"status": status})


@pytest.mark.parametrize(
    "status",
    [
        None,
        {"status_code": 0, "status_message": "SUCCESS"},
        {"status_code": 2, "status_message": "SUCCESS - no recent observations"},
    ],
)
def test_success_status_is_accepted(status: dict[str, Any] | None) -> None:
    assert isinstance(_forecast({"status": status}), BetterForecast)


@pytest.mark.filterwarnings("error")
def test_forecast_station_is_a_known_field() -> None:
    forecast = _forecast({"station": {"station_id": 1, "is_station_online": True}})
    assert forecast.station.station_id == 1


def test_enum_lookup_ignores_case_and_rejects_unknown_values() -> None:
    assert UnitsPrecip("IN") is UnitsPrecip.in_
    assert Icon("CLEAR-DAY") is Icon.clear_day
    with pytest.raises(ValueError, match="not a valid"):
        Icon("lava")


def test_enum_iteration_and_name_lookup() -> None:
    assert [member.value for member in DeviceType] == ["HB", "AR", "SK", "ST"]
    assert DeviceType["st"] is DeviceType.ST
    with pytest.raises(KeyError):
        DeviceType["nope"]


def test_obs_device_defaults_to_today() -> None:
    assert _query("obs_device") == {"day_offset": "0"}


def test_obs_device_time_range_is_sent_without_day_offset() -> None:
    query = _query("obs_device", time_start=1, time_end=2)
    assert query == {"time_start": "1", "time_end": "2"}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"time_start": 1},
        {"time_end": 1},
        {"day_offset": 0, "time_start": 1, "time_end": 2},
        {"day_offset": -1},
    ],
)
def test_obs_device_rejects_arguments_the_api_ignores(kwargs: dict[str, int]) -> None:
    with pytest.raises(ValueError, match=r"time_start|day_offset"):
        _query("obs_device", **kwargs)
