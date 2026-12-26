"""Code shared by the sync and async clients.

:class:`BaseClient` resolves settings and tokens, validates arguments, and describes
each API request as a :class:`Call`. The clients only add sending the request.
"""

import re
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Self

import httpx2

from tempestwx._models import (
    BetterForecast,
    StationObservation,
    StationObservationLatest,
    StationSet,
    StatsSet,
)
from tempestwx._models.device_observation import DeviceObservation
from tempestwx._models.units_default import (
    Bucket,
    UnitsDistance,
    UnitsPrecip,
    UnitsPressure,
    UnitsTemp,
    UnitsWind,
)
from tempestwx.settings import Settings
from tempestwx.settings_loader import load_settings
from tempestwx.version import __version__

from .response import parse_csv, parse_model, parse_object

# Tokens set by token_as(), keyed by each client's private key object. The mapping
# is replaced, never mutated, because contexts copied for other tasks share it.
_token_overrides: ContextVar[Mapping[object, str]] = ContextVar(
    "_token_overrides", default=MappingProxyType({})
)


@dataclass(frozen=True)
class Call[T]:
    """An API request and how to convert its response."""

    path: str
    parse: Callable[[httpx2.Response], T]
    params: Mapping[str, Any] = field(default_factory=dict)


class BaseClient:
    """Settings, token handling, and request building for the Tempest clients."""

    def __init__(self, token: str | None, settings: Settings | None) -> None:
        settings = settings or load_settings()
        if token is not None:
            settings = settings.with_overrides(token=token)
        self.settings = settings
        self._token = settings.token or ""
        # A dedicated object rather than id(self), which can be reused.
        self._token_key = object()

    def __repr__(self) -> str:
        masked_token = "***" if self.token else ""
        return f"{type(self).__name__}(token={masked_token!r})"

    @property
    def token(self) -> str:
        """The access token in use, including any set by :meth:`token_as`."""
        return _token_overrides.get().get(self._token_key, self._token)

    @token.setter
    def token(self, value: str) -> None:
        """Set the access token.

        Inside a :meth:`token_as` block, this only lasts until the block ends.
        """
        if self._token_key in _token_overrides.get():
            self._set_token_override(value)
        else:
            self._token = value

    @contextmanager
    def token_as(self, token: str) -> Generator[Self]:
        """Temporarily use another access token.

        Only affects this client, and only the current thread or async task.

        Args:
            token: Access token for calls made within the context.

        Yields:
            This client.

        Example:
            >>> with client.token_as("temporary_token"):
            ...     stations = client.stations()
        """
        previous = _token_overrides.get().get(self._token_key)
        self._set_token_override(token)
        try:
            yield self
        finally:
            # Restore only this client's entry, in case contexts for several
            # clients overlap without being nested.
            self._set_token_override(previous)

    def _set_token_override(self, value: str | None) -> None:
        """Set this client's token in the current context, or clear it if None."""
        overrides = dict(_token_overrides.get())
        if value is None:
            overrides.pop(self._token_key, None)
        else:
            overrides[self._token_key] = value
        _token_overrides.set(MappingProxyType(overrides))

    def _http_options(self) -> dict[str, Any]:
        """Options for an httpx2 client created by the SDK."""
        return {
            "timeout": self.settings.timeout,
            "headers": {"User-Agent": f"tempestwx/{__version__}"},
        }

    def _build_request(
        self, http: httpx2.Client | httpx2.AsyncClient, call: Call[Any]
    ) -> httpx2.Request:
        """Create the HTTP request for a call, using the current token."""
        return http.build_request(
            "GET",
            self.settings.api_uri_normalized + call.path,
            params={k: v for k, v in call.params.items() if v is not None},
            headers={"Authorization": f"Bearer {self.token}"},
        )

    # Calls. Each validates its arguments before anything is sent.

    def _get(self, path: str, params: Mapping[str, Any] | None) -> Call[dict[str, Any]]:
        if "://" in path:
            raise ValueError("path must be relative to the API base URI.")
        return Call(path.lstrip("/"), parse_object, params or {})

    def _stations(self) -> Call[StationSet]:
        return Call("stations", parse_model(StationSet))

    def _station(self, station_id: int) -> Call[StationSet]:
        _require_positive("station_id", station_id)
        return Call(f"stations/{station_id}", parse_model(StationSet))

    def _forecast(
        self, station_id: int, units: Mapping[str, str | None]
    ) -> Call[BetterForecast]:
        _require_positive("station_id", station_id)
        params = {"station_id": station_id, **self._unit_params(units)}
        return Call("better_forecast", parse_model(BetterForecast), params)

    def _stats(self, station_id: int) -> Call[StatsSet]:
        _require_positive("station_id", station_id)
        return Call(f"stats/station/{station_id}", parse_model(StatsSet))

    def _obs_station(
        self,
        station_id: int,
        *,
        start_time: int | None,
        end_time: int | None,
        bucket: Bucket | int | None,
        obs_fields: str,
        units: Mapping[str, str | None],
    ) -> Call[StationObservation]:
        _require_positive("station_id", station_id)
        _validate_time_range("start_time", start_time, "end_time", end_time)
        if start_time is None and end_time is not None:
            # The API would ignore it and return the latest observation.
            raise ValueError("end_time requires start_time.")
        if bucket is None:
            bucket = self.settings.units.bucket
        params = {
            "time_start": start_time,
            "time_end": end_time,
            "bucket": _to_enum("bucket", bucket, Bucket).value,
            "ob_fields": _normalize_fields(obs_fields),  # 'obs_fields' is ignored
            **self._unit_params(units),
        }
        path = f"observations/stn/{station_id}"
        return Call(path, parse_model(StationObservation), params)

    def _obs_station_latest(self, station_id: int) -> Call[StationObservationLatest]:
        _require_positive("station_id", station_id)
        path = f"observations/station/{station_id}"
        return Call(path, parse_model(StationObservationLatest))

    def _obs_device(
        self,
        device_id: int,
        day_offset: int | None,
        time_start: int | None,
        time_end: int | None,
    ) -> Call[DeviceObservation]:
        params = _device_params(device_id, day_offset, time_start, time_end)
        path = f"observations/device/{device_id}"
        return Call(path, parse_model(DeviceObservation), params)

    def _obs_device_csv(
        self,
        device_id: int,
        day_offset: int | None,
        time_start: int | None,
        time_end: int | None,
    ) -> Call[str]:
        params = _device_params(device_id, day_offset, time_start, time_end)
        path = f"observations/device/{device_id}"
        return Call(path, parse_csv, {**params, "format": "csv"})

    def _obs_device_latest(self, device_id: int) -> Call[DeviceObservation]:
        _require_positive("device_id", device_id)
        path = f"observations/device/{device_id}"
        return Call(path, parse_model(DeviceObservation))

    def _unit_params(self, units: Mapping[str, str | None]) -> dict[str, str]:
        """Validate unit arguments, using the client's settings for None."""
        return {
            name: _to_enum(
                name,
                getattr(self.settings.units, name) if value is None else value,
                _UNIT_TYPES[name],
            ).value
            for name, value in units.items()
        }


_UNIT_TYPES: dict[str, type[Enum]] = {
    "units_temp": UnitsTemp,
    "units_wind": UnitsWind,
    "units_pressure": UnitsPressure,
    "units_precip": UnitsPrecip,
    "units_distance": UnitsDistance,
}


def _to_enum[E: Enum](name: str, value: E | str | int, enum_class: type[E]) -> E:
    try:
        return enum_class(value)
    except ValueError:
        valid = [member.value for member in enum_class]
        raise ValueError(f"Invalid {name}: {value!r}. Valid: {valid}") from None


def _require_positive(name: str, value: int) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer.")


def _validate_time_range(
    start_name: str, start: int | None, end_name: str, end: int | None
) -> None:
    for name, value in ((start_name, start), (end_name, end)):
        if value is not None and value <= 0:
            raise ValueError(f"{name} must be a positive Unix epoch seconds value.")
    if start is not None and end is not None and start > end:
        raise ValueError(f"{start_name} cannot be greater than {end_name}.")


def _device_params(
    device_id: int,
    day_offset: int | None,
    time_start: int | None,
    time_end: int | None,
) -> dict[str, int | None]:
    """Validate device observation arguments, defaulting to today."""
    _require_positive("device_id", device_id)
    _validate_time_range("time_start", time_start, "time_end", time_end)
    # Given only one bound, the API ignores it and returns the latest observation.
    if (time_start is None) != (time_end is None):
        raise ValueError("time_start and time_end must be provided together.")
    if day_offset is not None and day_offset < 0:
        raise ValueError("day_offset must not be negative.")
    if time_start is None:
        return {"day_offset": day_offset or 0}
    if day_offset is not None:
        # The API ignores the time range if day_offset is also sent.
        raise ValueError("day_offset cannot be combined with a time range.")
    return {"time_start": time_start, "time_end": time_end}


def _normalize_fields(obs_fields: str) -> str | None:
    """Validate a comma-separated field list, returning None for all fields."""
    if not obs_fields:
        return None
    fields = [name.strip() for name in obs_fields.split(",") if name.strip()]
    if not fields:
        raise ValueError("obs_fields provided but no valid field names parsed.")
    invalid = [name for name in fields if not re.fullmatch(r"[a-z0-9_]+", name)]
    if invalid:
        raise ValueError(
            f"Invalid field name(s) in obs_fields: {invalid}. "
            "Field names must be snake_case alphanumeric."
        )
    return ",".join(fields)
