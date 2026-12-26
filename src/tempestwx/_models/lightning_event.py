"""Lightning event (evt_strike) array model."""

from pydantic import ConfigDict

from ._serializer import ArrayModel

Numeric = int | float | None


class LightningEvent(ArrayModel):
    """Structured representation of an evt_strike array entry.

    Indices (0..2):
    0: timestamp (s)
    1: distance (km)
    2: energy
    """

    timestamp: Numeric = None
    distance: Numeric = None
    energy: Numeric = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


__all__ = ["LightningEvent"]
