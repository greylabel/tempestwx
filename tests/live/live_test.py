"""Tests against the live API, for every endpoint and option.

Run with ``just check-live``. They need TEMPEST_ACCESS_TOKEN, in the environment or
.env, for an account with a station. They only read data.

Unknown fields fail these tests, to show when the API returns something new.
"""

import asyncio
import csv
import io
import time
from collections.abc import Generator
from enum import Enum
from typing import Any

import pytest

from tempestwx import AsyncTempest, Tempest, errors, load_settings, models

pytestmark = [pytest.mark.live, pytest.mark.filterwarnings("error")]

DAY = 86400
NOW = int(time.time())
UNITS: dict[str, type[Enum]] = {
    "units_temp": models.UnitsTemp,
    "units_wind": models.UnitsWind,
    "units_pressure": models.UnitsPressure,
    "units_precip": models.UnitsPrecip,
    "units_distance": models.UnitsDistance,
}
UNIT_VALUES = [
    pytest.param({name: unit.value}, id=f"{name}={unit.value}")
    for name, units in UNITS.items()
    for unit in units
]


@pytest.fixture(scope="module")
def client() -> Generator[Tempest]:
    settings = load_settings()
    if not settings.token:
        pytest.skip("TEMPEST_ACCESS_TOKEN is not set")
    with Tempest(settings=settings.with_overrides(timeout=20)) as client:
        yield client


@pytest.fixture(scope="module")
def station_id(client: Tempest) -> int:
    stations = client.stations().stations or []
    if not stations or stations[0].station_id is None:
        pytest.skip("The account has no station")
    return stations[0].station_id


@pytest.fixture(scope="module")
def device_id(client: Tempest, station_id: int) -> int:
    (station,) = client.station(station_id).stations or []
    for device in station.devices or []:
        if device.device_id and device.device_type is not models.DeviceType.HB:
            return device.device_id
    pytest.skip("The station has no device with sensors")


@pytest.mark.parametrize("units", UNIT_VALUES)
def test_forecast_units(
    client: Tempest, station_id: int, units: dict[str, Any]
) -> None:
    forecast = client.forecast(station_id, **units)
    assert forecast.current_conditions is not None
    assert forecast.units is not None
    assert forecast.units.model_dump().items() >= units.items()


@pytest.mark.parametrize("units", UNIT_VALUES)
def test_station_units(client: Tempest, station_id: int, units: dict[str, Any]) -> None:
    observation = client.obs_station(station_id, **units)
    assert observation.units is not None
    assert observation.units.model_dump().items() >= units.items()


@pytest.mark.parametrize(("bucket", "days"), [(1, 1), (5, 5), (30, 30), (180, 180)])
def test_station_buckets(
    client: Tempest, station_id: int, bucket: int, days: int
) -> None:
    start = NOW - days * DAY
    observation = client.obs_station(
        station_id, time_start=start, time_end=NOW, bucket=bucket
    )
    assert len(observation.rows()) > 1
    with pytest.raises(errors.BadRequestError, match="cannot exceed"):
        client.obs_station(
            station_id, time_start=start - 2 * DAY, time_end=NOW, bucket=bucket
        )


def test_station_fields(client: Tempest, station_id: int) -> None:
    observation = client.obs_station(station_id, obs_fields="wind_avg,air_temp")
    expected = ["timestamp", "report_interval", "wind_avg", "air_temp"]
    assert observation.ob_fields == expected
    fields = client.obs_station(station_id).ob_fields or []
    assert set(fields) == set(models.StationObservationRow.model_fields)


def test_station_latest(client: Tempest, station_id: int) -> None:
    assert client.obs_station_latest(station_id).obs


@pytest.mark.parametrize("days", [0.1, 1, 3, 10, 60, 300])
def test_device_ranges(client: Tempest, device_id: int, days: float) -> None:
    start = int(NOW - days * DAY)
    observation = client.obs_device(device_id, time_start=start, time_end=NOW)
    assert observation.obs is not None
    assert len(observation.obs) > 1
    assert [row.to_array() for row in observation.rows()] == observation.obs


@pytest.mark.parametrize("day_offset", [None, 0, 1, 30])
def test_device_days(client: Tempest, device_id: int, day_offset: int | None) -> None:
    assert client.obs_device(device_id, day_offset=day_offset).rows()


def test_device_latest(client: Tempest, device_id: int) -> None:
    observation = client.obs_device_latest(device_id)
    assert len(observation.rows()) == 1
    assert observation.summary is not None


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"day_offset": 1}, {"time_start": NOW - 5 * DAY, "time_end": NOW}],
)
def test_device_csv(client: Tempest, device_id: int, kwargs: dict[str, int]) -> None:
    text = client.obs_device_csv(device_id, **kwargs)
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) > 1
    assert "timestamp" in rows[0]


def test_stats(client: Tempest, station_id: int) -> None:
    stats = client.stats(station_id)
    for rows in (stats.days(), stats.weeks(), stats.months(), stats.years()):
        assert rows[-1].date is not None
    all_time, dates = stats.all_time(), stats.all_time_dates()
    assert all_time is not None
    assert dates is not None
    assert len(stats.weeks()) == len(stats.week_dates())
    assert dates.temperature_high is not None


def test_errors(client: Tempest) -> None:
    with pytest.raises(errors.NotFoundError):
        client.obs_station(1)
    with client.token_as("invalid"), pytest.raises(errors.UnauthorisedError):
        client.stations()


def test_async_client(client: Tempest, station_id: int, device_id: int) -> None:
    async def run() -> None:
        async with AsyncTempest(settings=client.settings) as api:
            results = await asyncio.gather(
                api.stations(),
                api.station(station_id),
                api.forecast(station_id),
                api.obs_station(station_id),
                api.obs_station_latest(station_id),
                api.obs_device(device_id),
                api.obs_device_csv(device_id),
                api.obs_device_latest(device_id),
                api.stats(station_id),
            )
        assert all(results)

    asyncio.run(run())
