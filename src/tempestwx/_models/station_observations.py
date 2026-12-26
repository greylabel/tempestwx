"""StationObservation model."""

from pydantic import ConfigDict, Field

from ._serializer import Model
from .station_observation_row import StationObservationRow
from .station_units import StationUnits
from .status import Status


class StationObservation(Model):
    station_id: int | None = None  # int32
    type_: str | None = Field(None, alias="type")  # string
    ob_fields: list[str] | None = None  # array
    status: Status | None = None  # object
    source: str | None = None  # string
    units: StationUnits | None = None  # object
    timezone: str | None = None  # string

    # Arrays of values, laid out according to ob_fields. See rows().
    obs: list[list[float | int | str | None]] | None = None

    def rows(self) -> list[StationObservationRow]:
        """Return ``obs`` as named rows, oldest first."""
        fields = self.ob_fields or []
        return [
            StationObservationRow(**dict(zip(fields, array, strict=False)))
            for array in self.obs or []
        ]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
        strict=True,
    )


__all__ = ["StationObservation"]
