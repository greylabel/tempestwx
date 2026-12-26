"""SKY Observation (obs_sky) array model."""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class SkyObservation(ArrayModel):
    """Structured representation of an obs_sky array entry.

    Indices (0..16):
    0: timestamp (s)
    1: lux
    2: uv
    3: rain_accumulation (mm)
    4: wind_lull (m/s)
    5: wind_average (m/s)
    6: wind_gust (m/s)
    7: wind_direction (deg)
    8: battery (V)
    9: reporting_interval (min)
    10: solar_radiation (W/m^2)
    11: local_day_rain_accumulation (mm)
    12: precipitation_type
    13: wind_interval (seconds)
    14: nearcast_rain_accumulation (mm)
    15: local_day_nearcast_rain_accumulation (mm)
    16: precipitation_analysis_type
    """

    timestamp: Numeric = None
    lux: Numeric = None
    uv: Numeric = None
    rain_accumulation: Numeric = None
    wind_lull: Numeric = None
    wind_average: Numeric = None
    wind_gust: Numeric = None
    wind_direction: Numeric = None
    battery: Numeric = None
    reporting_interval: Numeric = None
    solar_radiation: Numeric = None
    local_day_rain_accumulation: Numeric = None
    precipitation_type: int | None = None
    wind_interval: Numeric = None
    nearcast_rain_accumulation: Numeric = None
    local_day_nearcast_rain_accumulation: Numeric = None
    precipitation_analysis_type: int | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["SkyObservation"]
