"""StationObservationRow model."""

from pydantic import ConfigDict

from ._serializer import Model

Numeric = int | float | None


class StationObservationRow(Model):
    """One station observation, in the units requested.

    Fields left out of the request are None.
    """

    timestamp: int | None = None  # epoch seconds, UTC
    report_interval: Numeric = None  # minutes
    wind_lull: Numeric = None
    wind_avg: Numeric = None
    wind_gust: Numeric = None
    wind_dir: Numeric = None  # degrees
    station_pressure: Numeric = None
    sea_level_pressure: Numeric = None
    air_temp: Numeric = None
    rh: Numeric = None  # percent
    illuminance: Numeric = None  # lux
    uv: Numeric = None  # index
    solar_radiation: Numeric = None  # W/m^2
    precip_accumulation: Numeric = None
    local_day_precip_accumulation: Numeric = None
    precip_type: int | None = None  # 0 none, 1 rain, 2 hail, 3 rain+hail
    strike_count: Numeric = None
    strike_distance: Numeric = None
    # Rain corrected with Nearcast data
    nc_precip_accumulation: Numeric = None
    nc_local_day_precip_accumulation: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["StationObservationRow"]
