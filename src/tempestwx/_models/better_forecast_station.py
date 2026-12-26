"""BetterForecastStation model."""

from pydantic import ConfigDict

from ._serializer import Model


class BetterForecastStation(Model):
    """Station details returned with a forecast. Not in the API docs."""

    station_id: int | None = None
    agl: float | int | None = None  # height above ground level
    elevation: float | int | None = None
    is_station_online: bool | None = None
    state: int | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
        strict=True,
    )


__all__ = ["BetterForecastStation"]
