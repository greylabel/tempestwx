"""StatsSet model."""

from collections.abc import Sequence
from typing import Any

from pydantic import ConfigDict, Field

from tempestwx._models.status import Status

from ._serializer import ArrayModel, Model
from .stats_row import StatsDates, StatsValues


def _rows[R: ArrayModel](
    row_type: type[R], arrays: Sequence[Sequence[Any]] | None
) -> list[R]:
    return [row_type.from_array(array) for array in arrays or []]


class StatsSet(Model):
    status: Status | None = None  # object
    station_id: int | None = None  # int32
    type_: str | None = Field(None, alias="type")  # string
    first_ob_local_day: str | None = None  # string
    last_ob_local_day: str | None = None  # string
    stats_day: list[list[str | int | float | None]] | None = None  # array of arrays

    # Omitted from docs but present in API
    stats_week: list[list[str | int | float | None]] | None = (
        None  # array of arrays of string | int32 | float | null
    )
    stats_month: list[list[str | int | float | None]] | None = (
        None  # array of arrays of string | int32 | float | null
    )
    stats_year: list[list[str | int | float | None]] | None = (
        None  # array of arrays of string | int32 | float | null
    )
    stats_alltime: list[str | int | float | None] | None = (
        None  # array of string | int32 | float | null
    )
    stats_week_time: list[list[str | None]] | None = (
        None  # array of arrays of strings | nulls
    )
    stats_month_time: list[list[str | None]] | None = (
        None  # array of arrays of strings | nulls
    )
    stats_year_time: list[list[str | None]] | None = (
        None  # array of arrays of strings | nulls
    )
    stats_alltime_time: list[str | None] | None = None  # array of strings | nulls
    last_ob_day_local: str | None = None  # string
    first_ob_day_local: str | None = None  # string

    def days(self) -> list[StatsValues]:
        """Return ``stats_day`` as named rows, oldest first."""
        return _rows(StatsValues, self.stats_day)

    def weeks(self) -> list[StatsValues]:
        """Return ``stats_week`` as named rows, oldest first."""
        return _rows(StatsValues, self.stats_week)

    def months(self) -> list[StatsValues]:
        """Return ``stats_month`` as named rows, oldest first."""
        return _rows(StatsValues, self.stats_month)

    def years(self) -> list[StatsValues]:
        """Return ``stats_year`` as named rows, oldest first."""
        return _rows(StatsValues, self.stats_year)

    def all_time(self) -> StatsValues | None:
        """Return ``stats_alltime`` as a named row."""
        return (
            StatsValues.from_array(self.stats_alltime) if self.stats_alltime else None
        )

    def week_dates(self) -> list[StatsDates]:
        """Return the dates of the highs and lows in :meth:`weeks`."""
        return _rows(StatsDates, self.stats_week_time)

    def month_dates(self) -> list[StatsDates]:
        """Return the dates of the highs and lows in :meth:`months`."""
        return _rows(StatsDates, self.stats_month_time)

    def year_dates(self) -> list[StatsDates]:
        """Return the dates of the highs and lows in :meth:`years`."""
        return _rows(StatsDates, self.stats_year_time)

    def all_time_dates(self) -> StatsDates | None:
        """Return the dates of the highs and lows in :meth:`all_time`."""
        times = self.stats_alltime_time
        return StatsDates.from_array(times) if times else None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
        strict=True,
    )


__all__ = ["StatsSet"]
