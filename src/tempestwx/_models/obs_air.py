"""AIR Observation (obs_air) array model."""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class AirObservation(ArrayModel):
    """Structured representation of an obs_air array entry.

    Indices (0..7):
    0: timestamp (s)
    1: pressure (mb)
    2: air_temperature (C)
    3: relative_humidity (%)
    4: lightning_strike_count
    5: lightning_average_distance (km)
    6: battery (V)
    7: reporting_interval (min)
    """

    timestamp: Numeric = None
    pressure: Numeric = None
    air_temperature: Numeric = None
    relative_humidity: Numeric = None
    lightning_strike_count: Numeric = None
    lightning_average_distance: Numeric = None
    battery: Numeric = None
    reporting_interval: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["AirObservation"]
