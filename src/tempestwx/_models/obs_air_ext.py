"""AIR Daily Observation (obs_air_ext) array model.

Structured representation of the obs_air_ext (daily) array returned by the API.
"""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class AirDailyObservation(ArrayModel):
    """Structured representation of an obs_air_ext array entry.

    Indices (0..13):
    0: date (documented as epoch seconds, but obs_st_ext sends YYYY-MM-DD)
    1: average_pressure (mb)
    2: average_temperature (°C)
    3: average_humidity (%)
    4: strike_count
    5: average_strike_distance (km)
    6: highest_temperature (°C)
    7: lowest_temperature (°C)
    8: highest_pressure (mb)
    9: lowest_pressure (mb)
    10: highest_humidity (%)
    11: lowest_humidity (%)
    12: record_count
    13: battery (V)
    """

    date: str | int | None = None
    average_pressure: Numeric = None
    average_temperature: Numeric = None
    average_humidity: Numeric = None
    strike_count: Numeric = None
    average_strike_distance: Numeric = None
    highest_temperature: Numeric = None
    lowest_temperature: Numeric = None
    highest_pressure: Numeric = None
    lowest_pressure: Numeric = None
    highest_humidity: Numeric = None
    lowest_humidity: Numeric = None
    record_count: Numeric = None
    battery: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["AirDailyObservation"]
