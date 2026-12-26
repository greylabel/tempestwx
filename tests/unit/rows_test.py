"""Tests for the named forms of observation and statistics arrays."""

from typing import Any

import pytest

from tempestwx._models._serializer import ArrayModel
from tempestwx._models.device_observation import DeviceObservation
from tempestwx._models.lightning_event import LightningEvent
from tempestwx._models.obs_air import AirObservation
from tempestwx._models.obs_air_ext import AirDailyObservation
from tempestwx._models.obs_sky import SkyObservation
from tempestwx._models.obs_sky_ext import SkyDailyObservation
from tempestwx._models.obs_st import TempestObservation
from tempestwx._models.obs_st_ext import TempestDailyObservation
from tempestwx._models.rapid_wind import RapidWind
from tempestwx._models.station_observations import StationObservation
from tempestwx._models.stats_row import StatsDates, StatsValues
from tempestwx._models.stats_set import StatsSet

pytestmark = pytest.mark.filterwarnings("error")

# Shapes captured from the live API, except AIR and SKY, which come from the docs.
ST = [1588948614, 0.18, 0.22, 0.27, 144, 6, 1017.57, 22.37, 50.26, 328, 0.03, 3]
ST += [0.0, 0, 0, 0, 2.41, 1, 1.5, 0.0, 1.25, 1]
DAY: list[float | None] = [
    810.3,
    813.8,
    808.4,
    -3.5,
    0.1,
    -6.4,
    75,
    94,
    44,
    5948,
    41873,
    0,
]
DAY += [0.2, 1.17, 0.0, 50, 349, 0, 1.4, 6.73, 0.0, 171, 15, 0, None, 1240, 2.4]
DAY += [0, 0, 0, 0, 0, 0]
AIR = [1493164835, 835.0, 10.0, 45, 0, 0, 3.46, 1]
SKY = [1493321340, 9000, 10, 0.0, 2.6, 4.6, 7.4, 187, 3.12, 1, 130, None, 0, 3]


@pytest.mark.parametrize(
    ("type_", "array", "row_type", "expected"),
    [
        (
            "obs_st",
            ST,
            TempestObservation,
            {
                "air_temperature": 22.37,
                "battery": 2.41,
                "precipitation_analysis_type": 1,
            },
        ),
        (
            "obs_st_ext",
            ["2026-12-25", *DAY],
            TempestDailyObservation,
            {
                "date": "2026-12-25",
                "highest_temperature": 0.1,
                "average_temperature": -3.5,
                "lowest_temperature": -6.4,
            },
        ),
        ("obs_air", AIR, AirObservation, {"pressure": 835.0, "reporting_interval": 1}),
        ("obs_sky", SKY, SkyObservation, {"wind_gust": 7.4, "wind_interval": 3}),
        (
            "obs_air_ext",
            list(range(14)),
            AirDailyObservation,
            {"highest_temperature": 6, "battery": 13},
        ),
        (
            "obs_sky_ext",
            list(range(23)),
            SkyDailyObservation,
            {"battery": 16, "local_day_nearcast_precipitation_minutes": 22},
        ),
    ],
)
def test_device_rows(
    type_: str, array: list[Any], row_type: type[ArrayModel], expected: dict[str, Any]
) -> None:
    observation = DeviceObservation(type=type_, obs=[array])
    (row,) = observation.rows()
    assert type(row) is row_type
    assert row.model_dump(include=set(expected)) == expected
    assert row.to_array()[: len(array)] == array


def test_device_row_ignores_extra_value_sent_with_day_offset() -> None:
    (row,) = DeviceObservation(type="obs_st", obs=[[*ST, 1]]).rows()
    assert row.to_array() == ST


def test_device_rows_without_observations() -> None:
    assert DeviceObservation(type="obs_st", obs=None).rows() == []


def test_device_rows_with_unknown_type() -> None:
    with pytest.raises(ValueError, match="Unknown observation type: 'obs_new'"):
        DeviceObservation(type="obs_new", obs=[[1]]).rows()


def test_station_rows_follow_ob_fields() -> None:
    observation = StationObservation(
        ob_fields=["timestamp", "report_interval", "rh", "air_temp"],
        obs=[[1, 1, 95, -6.3], [2, 1, 94, None]],
    )
    first, second = observation.rows()
    assert (first.timestamp, first.rh, first.air_temp) == (1, 95, -6.3)
    assert (second.air_temp, second.wind_avg) == (None, None)
    assert StationObservation().rows() == []


def test_stats_rows() -> None:
    values: list[Any] = ["2026-12-21", *DAY]
    dates: list[str | None] = [
        "2026-12-21",
        None,
        "2026-12-24",
        "2026-12-22",
        *[None] * 30,
    ]
    stats = StatsSet(
        stats_day=[values],
        stats_week=[values],
        stats_month=[values],
        stats_year=[values],
        stats_alltime=values,
        stats_week_time=[dates],
        stats_month_time=[dates],
        stats_year_time=[dates],
        stats_alltime_time=dates,
    )
    for rows in (stats.days(), stats.weeks(), stats.months(), stats.years()):
        assert rows == [stats.all_time()]
    for date_rows in (stats.week_dates(), stats.month_dates(), stats.year_dates()):
        assert date_rows == [stats.all_time_dates()]

    all_time, all_time_dates = stats.all_time(), stats.all_time_dates()
    assert isinstance(all_time, StatsValues)
    assert isinstance(all_time_dates, StatsDates)
    assert (all_time.date, all_time.pressure_high) == ("2026-12-21", 813.8)
    assert all_time_dates.pressure_high == "2026-12-24"
    assert all_time.to_array() == values


def test_empty_stats() -> None:
    stats = StatsSet()
    assert stats.days() == []
    assert stats.all_time() is None
    assert stats.all_time_dates() is None


def test_event_arrays() -> None:
    assert RapidWind.from_array([1493322445, 2.3, 128]).wind_speed == 2.3
    assert LightningEvent.from_array([1493322445, 27, 3848]).distance == 27
