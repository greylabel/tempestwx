"""DeviceObservation model."""

from pydantic import ConfigDict, Field

from ._serializer import Model
from .device_observation_summary import DeviceObservationSummary
from .obs_air import AirObservation
from .obs_air_ext import AirDailyObservation
from .obs_sky import SkyObservation
from .obs_sky_ext import SkyDailyObservation
from .obs_st import TempestObservation
from .obs_st_ext import TempestDailyObservation
from .status import Status

type DeviceRow = (
    TempestObservation
    | TempestDailyObservation
    | AirObservation
    | AirDailyObservation
    | SkyObservation
    | SkyDailyObservation
)

_ROW_TYPES: dict[str | None, type[DeviceRow]] = {
    "obs_st": TempestObservation,
    "obs_st_ext": TempestDailyObservation,
    "obs_air": AirObservation,
    "obs_air_ext": AirDailyObservation,
    "obs_sky": SkyObservation,
    "obs_sky_ext": SkyDailyObservation,
}


class DeviceObservation(Model):
    status: Status | None = None  # object
    device_id: int | None = None  # int32
    type_: str | None = Field(None, alias="type")  # string
    source: str | None = None  # string
    summary: DeviceObservationSummary | None = None  # object
    bucket_step_minutes: float | int | None = None  # number

    # Omitted from docs but present in API, for daily summaries
    tz_name: str | None = None  # string

    # Arrays of values, laid out according to type_. See rows().
    obs: list[list[float | int | str | None]] | None = None

    def rows(self) -> list[DeviceRow]:
        """Return ``obs`` as named rows, in metric units and oldest first.

        The row type depends on the device and the time range: long ranges return
        daily summaries, such as :class:`TempestDailyObservation`.

        Raises:
            ValueError: If the API sent an observation type the SDK doesn't know.
        """
        if not self.obs:
            return []
        row_type = _ROW_TYPES.get(self.type_)
        if row_type is None:
            raise ValueError(f"Unknown observation type: {self.type_!r}")
        return [row_type.from_array(array) for array in self.obs]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
        strict=True,
    )


__all__ = ["DeviceObservation", "DeviceRow"]
