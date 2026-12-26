"""Tests for unit, bucket, and field parameters, and the enums behind them."""

import pytest

from tempestwx import Settings, UnitsOverrides, load_settings
from tempestwx.models import Bucket, DeviceType, Icon, UnitsPrecip, UnitsTemp

from ..conftest import FakeApi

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

both = pytest.mark.parametrize("method", ["forecast", "obs_station"])


@both
def test_units_default_to_metric(api: FakeApi, method: str) -> None:
    api.call(method, 1)
    assert api.params.items() >= METRIC.items()


@both
def test_units_come_from_settings(api: FakeApi, method: str) -> None:
    api.settings = Settings(token="t").with_overrides(
        units_overrides=UnitsOverrides(
            temp=UnitsTemp.f,
            wind="mph",
            pressure="inhg",
            precip=UnitsPrecip.in_,
            distance="mi",
            bucket=Bucket.THIRTY,
        )
    )
    api.call(method, 1)
    query = api.params
    assert query.items() >= IMPERIAL.items()
    if method == "obs_station":
        assert query["bucket"] == "30"


@both
def test_units_come_from_environment(
    api: FakeApi, method: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_TEMPERATURE", "f")
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_PRECIP", "in")
    api.settings = load_settings()
    api.call(method, 1)
    query = api.params
    assert (query["units_temp"], query["units_precip"]) == ("f", "in")


@both
def test_unit_arguments_override_settings(api: FakeApi, method: str) -> None:
    api.settings = Settings(token="t").with_overrides(
        units_overrides=UnitsOverrides(temp=UnitsTemp.f)
    )
    api.call(method, 1, units_temp="C")
    assert api.params["units_temp"] == "c"
    api.call(method, 1, **IMPERIAL)
    assert api.params.items() >= IMPERIAL.items()


@both
def test_invalid_unit_raises_value_error(api: FakeApi, method: str) -> None:
    with pytest.raises(ValueError, match="Invalid units_temp: 'kelvin'"):
        api.call(method, 1, units_temp="kelvin")
    assert api.requests == []


def test_invalid_bucket_raises_value_error(api: FakeApi) -> None:
    with pytest.raises(ValueError, match="Invalid bucket: 7"):
        api.call("obs_station", 1, bucket=7)


def test_obs_fields_uses_the_parameter_the_api_reads(api: FakeApi) -> None:
    api.call("obs_station", 1, obs_fields="air_temp, wind_avg")
    assert api.params["ob_fields"] == "air_temp,wind_avg"
    api.call("obs_station", 1)
    assert "ob_fields" not in api.params


@pytest.mark.parametrize("obs_fields", [" , ", "Air Temp", "rh;uv"])
def test_invalid_obs_fields(api: FakeApi, obs_fields: str) -> None:
    with pytest.raises(ValueError, match="obs_fields"):
        api.call("obs_station", 1, obs_fields=obs_fields)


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
