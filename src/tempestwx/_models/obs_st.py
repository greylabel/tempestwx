"""Tempest Observation (obs_st) array model.

Structured representation of the obs_st array returned by the API.
"""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class TempestObservation(ArrayModel):
    """Structured representation of an obs_st array entry.

    Indices (0..21):
    0: timestamp (epoch s UTC)
    1: wind_lull (m/s)
    2: wind_average (m/s)
    3: wind_gust (m/s)
    4: wind_direction (deg)
    5: wind_interval (seconds)
    6: pressure (mb)
    7: air_temperature (C)
    8: relative_humidity (%)
    9: lux (illuminance, lx)
    10: uv (index)
    11: solar_radiation (W/m^2)
    12: rain_accumulation (mm)
    13: precipitation_type (0 none, 1 rain, 2 hail, 3 rain+hail)
    14: lightning_average_distance (km)
    15: lightning_strike_count
    16: battery (V)
    17: reporting_interval (min)
    18: local_day_rain_accumulation (mm)
    19: nearcast_rain_accumulation (mm)
    20: local_day_nearcast_rain_accumulation (mm)
    21: precipitation_analysis_type (0 none, 1 on, 2 off)
    """

    timestamp: Numeric = None
    wind_lull: Numeric = None
    wind_average: Numeric = None
    wind_gust: Numeric = None
    wind_direction: Numeric = None
    wind_interval: Numeric = None
    pressure: Numeric = None
    air_temperature: Numeric = None
    relative_humidity: Numeric = None
    lux: Numeric = None
    uv: Numeric = None
    solar_radiation: Numeric = None
    rain_accumulation: Numeric = None
    precipitation_type: int | None = None
    lightning_average_distance: Numeric = None
    lightning_strike_count: Numeric = None
    battery: Numeric = None
    reporting_interval: Numeric = None
    local_day_rain_accumulation: Numeric = None
    nearcast_rain_accumulation: Numeric = None
    local_day_nearcast_rain_accumulation: Numeric = None
    precipitation_analysis_type: int | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["TempestObservation"]
