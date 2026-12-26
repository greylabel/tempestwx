"""Tempest Daily Observation (obs_st_ext) array model.

A summary of observation data collected from midnight to midnight in the
station's local timezone.
"""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class TempestDailyObservation(ArrayModel):
    """Structured representation of an obs_st_ext array entry.

    Indices (0..33):
    0: date (local day, YYYY-MM-DD; the docs wrongly say epoch seconds)
    1: average_pressure (mb)
    2: highest_pressure (mb)
    3: lowest_pressure (mb)
    4: average_temperature (°C)
    5: highest_temperature (°C)
    6: lowest_temperature (°C)
    7: average_humidity (%)
    8: highest_humidity (%)
    9: lowest_humidity (%)
    10: average_illuminance (lux)
    11: highest_illuminance (lux)
    12: lowest_illuminance (lux)
    13: average_uv (index)
    14: highest_uv (index)
    15: lowest_uv (index)
    16: average_solar_radiation (W/m^2)
    17: highest_solar_radiation (W/m^2)
    18: lowest_solar_radiation (W/m^2)
    19: average_wind_speed (m/s)
    20: wind_gust (m/s)
    21: wind_lull (m/s)
    22: average_wind_direction (deg)
    23: wind_sample_interval (seconds)
    24: strike_count
    25: average_strike_distance (km)
    26: record_count
    27: battery (V)
    28: local_day_rain_accumulation (mm)
    29: local_day_nearcast_rain_accumulation (mm)
    30: local_day_precipitation_minutes (minutes)
    31: local_day_nearcast_precipitation_minutes (minutes)
    32: precipitation_type (0 none, 1 rain, 2 hail, 3 rain+hail)
    33: precipitation_analysis_type (0 none, 1 on, 2 off)
    """

    date: str | None = None
    average_pressure: Numeric = None
    highest_pressure: Numeric = None
    lowest_pressure: Numeric = None
    average_temperature: Numeric = None
    highest_temperature: Numeric = None
    lowest_temperature: Numeric = None
    average_humidity: Numeric = None
    highest_humidity: Numeric = None
    lowest_humidity: Numeric = None
    average_illuminance: Numeric = None
    highest_illuminance: Numeric = None
    lowest_illuminance: Numeric = None
    average_uv: Numeric = None
    highest_uv: Numeric = None
    lowest_uv: Numeric = None
    average_solar_radiation: Numeric = None
    highest_solar_radiation: Numeric = None
    lowest_solar_radiation: Numeric = None
    average_wind_speed: Numeric = None
    wind_gust: Numeric = None
    wind_lull: Numeric = None
    average_wind_direction: Numeric = None
    wind_sample_interval: Numeric = None
    strike_count: Numeric = None
    average_strike_distance: Numeric = None
    record_count: Numeric = None
    battery: Numeric = None
    local_day_rain_accumulation: Numeric = None
    local_day_nearcast_rain_accumulation: Numeric = None
    local_day_precipitation_minutes: Numeric = None
    local_day_nearcast_precipitation_minutes: Numeric = None
    precipitation_type: int | None = None
    precipitation_analysis_type: int | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["TempestDailyObservation"]
