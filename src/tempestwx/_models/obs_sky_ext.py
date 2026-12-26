"""SKY Daily Observation (obs_sky_ext) array model."""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class SkyDailyObservation(ArrayModel):
    """Structured representation of an obs_sky_ext array entry.

    Indices (0..22):
    0: date (documented as epoch seconds, but obs_st_ext sends YYYY-MM-DD)
    1: average_illuminance (lux)
    2: average_uv (index)
    3: local_day_rain_accumulation (mm)
    4: wind_lull (m/s)
    5: average_wind_speed (m/s)
    6: wind_gust (m/s)
    7: average_wind_direction (deg)
    8: highest_illuminance (lux)
    9: lowest_illuminance (lux)
    10: highest_uv (index)
    11: lowest_uv (index)
    12: record_count
    13: average_solar_radiation (W/m^2)
    14: highest_solar_radiation (W/m^2)
    15: lowest_solar_radiation (W/m^2)
    16: battery (V)
    17: local_day_nearcast_rain_accumulation (mm)
    18: precipitation_analysis_type (0 none, 1 on, 2 off)
    19: local_day_precipitation_minutes (minutes)
    20: wind_sample_interval (seconds)
    21: precipitation_type (0 none, 1 rain, 2 hail, 3 rain+hail)
    22: local_day_nearcast_precipitation_minutes (minutes)
    """

    date: str | int | None = None
    average_illuminance: Numeric = None
    average_uv: Numeric = None
    local_day_rain_accumulation: Numeric = None
    wind_lull: Numeric = None
    average_wind_speed: Numeric = None
    wind_gust: Numeric = None
    average_wind_direction: Numeric = None
    highest_illuminance: Numeric = None
    lowest_illuminance: Numeric = None
    highest_uv: Numeric = None
    lowest_uv: Numeric = None
    record_count: Numeric = None
    average_solar_radiation: Numeric = None
    highest_solar_radiation: Numeric = None
    lowest_solar_radiation: Numeric = None
    battery: Numeric = None
    local_day_nearcast_rain_accumulation: Numeric = None
    precipitation_analysis_type: int | None = None
    local_day_precipitation_minutes: Numeric = None
    wind_sample_interval: Numeric = None
    precipitation_type: int | None = None
    local_day_nearcast_precipitation_minutes: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["SkyDailyObservation"]
