"""Rapid Wind (rapid_wind) array model."""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class RapidWind(ArrayModel):
    """Structured representation of a rapid_wind array entry.

    Indices (0..2):
    0: timestamp (s)
    1: wind_speed (m/s)
    2: wind_direction (deg)
    """

    timestamp: Numeric = None
    wind_speed: Numeric = None
    wind_direction: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["RapidWind"]
