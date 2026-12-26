"""Asynchronous Tempest client."""

from collections.abc import Coroutine, Mapping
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

from .base import BaseClient, Call
from .response import network_error


class AsyncTempest(BaseClient):
    """Asynchronous client for the Tempest Home API.

    Has the same methods as :class:`Tempest`, which documents them. Each returns a
    coroutine. Arguments are checked and the access token is read when the method is
    called, not when the coroutine is awaited.

    Args:
        token: Access token. Defaults to the one in the settings, which normally
            comes from TEMPEST_ACCESS_TOKEN.
        http_client: Custom HTTP client, for example to use a proxy or HTTP/2. You
            are responsible for closing it, and the timeout in the settings does
            not apply to it.
        settings: Settings to use instead of those from :func:`load_settings`.

    Example:
        >>> async with AsyncTempest() as client:
        ...     stations = await client.stations()
        ...     forecast = await client.forecast(station_id=12345)
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        http_client: httpx2.AsyncClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        super().__init__(token, settings)
        self._owns_http = http_client is None
        self._http = http_client or httpx2.AsyncClient(**self._http_options())

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the HTTP client, unless it was passed as ``http_client``."""
        if self._owns_http:
            await self._http.aclose()

    # Not 'async def', and neither are the methods below: the request has to be
    # built when the method is called, so that token_as() applies to it.
    def _send[T](self, call: Call[T]) -> Coroutine[Any, Any, T]:
        return self._send_request(self._build_request(self._http, call), call)

    async def _send_request[T](self, request: httpx2.Request, call: Call[T]) -> T:
        try:
            response = await self._http.send(request)
        except httpx2.RequestError as exc:
            raise network_error(exc, request) from exc
        return call.parse(response)

    def get(
        self, path: str, params: Mapping[str, Any] | None = None
    ) -> Coroutine[Any, Any, dict[str, Any]]:
        """Async version of :meth:`Tempest.get`."""
        return self._send(self._get(path, params))

    def stations(self) -> Coroutine[Any, Any, StationSet]:
        """Async version of :meth:`Tempest.stations`."""
        return self._send(self._stations())

    def station(self, station_id: int) -> Coroutine[Any, Any, StationSet]:
        """Async version of :meth:`Tempest.station`."""
        return self._send(self._station(station_id))

    def forecast(
        self,
        station_id: int,
        *,
        units_temp: UnitsTemp | str | None = None,
        units_wind: UnitsWind | str | None = None,
        units_pressure: UnitsPressure | str | None = None,
        units_precip: UnitsPrecip | str | None = None,
        units_distance: UnitsDistance | str | None = None,
    ) -> Coroutine[Any, Any, BetterForecast]:
        """Async version of :meth:`Tempest.forecast`."""
        units = {
            "units_temp": units_temp,
            "units_wind": units_wind,
            "units_pressure": units_pressure,
            "units_precip": units_precip,
            "units_distance": units_distance,
        }
        return self._send(self._forecast(station_id, units))

    def obs_station(
        self,
        station_id: int,
        *,
        start_time: int | None = None,
        end_time: int | None = None,
        bucket: Bucket | int | None = None,
        obs_fields: str = "",
        units_temp: UnitsTemp | str | None = None,
        units_wind: UnitsWind | str | None = None,
        units_pressure: UnitsPressure | str | None = None,
        units_precip: UnitsPrecip | str | None = None,
        units_distance: UnitsDistance | str | None = None,
    ) -> Coroutine[Any, Any, StationObservation]:
        """Async version of :meth:`Tempest.obs_station`."""
        units = {
            "units_temp": units_temp,
            "units_wind": units_wind,
            "units_pressure": units_pressure,
            "units_precip": units_precip,
            "units_distance": units_distance,
        }
        call = self._obs_station(
            station_id,
            start_time=start_time,
            end_time=end_time,
            bucket=bucket,
            obs_fields=obs_fields,
            units=units,
        )
        return self._send(call)

    def obs_station_latest(
        self, station_id: int
    ) -> Coroutine[Any, Any, StationObservationLatest]:
        """Async version of :meth:`Tempest.obs_station_latest`."""
        return self._send(self._obs_station_latest(station_id))

    def obs_device(
        self,
        device_id: int,
        *,
        day_offset: int | None = None,
        time_start: int | None = None,
        time_end: int | None = None,
    ) -> Coroutine[Any, Any, DeviceObservation]:
        """Async version of :meth:`Tempest.obs_device`."""
        return self._send(self._obs_device(device_id, day_offset, time_start, time_end))

    def obs_device_csv(
        self,
        device_id: int,
        *,
        day_offset: int | None = None,
        time_start: int | None = None,
        time_end: int | None = None,
    ) -> Coroutine[Any, Any, str]:
        """Async version of :meth:`Tempest.obs_device_csv`."""
        call = self._obs_device_csv(device_id, day_offset, time_start, time_end)
        return self._send(call)

    def obs_device_latest(
        self, device_id: int
    ) -> Coroutine[Any, Any, DeviceObservation]:
        """Async version of :meth:`Tempest.obs_device_latest`."""
        return self._send(self._obs_device_latest(device_id))

    def stats(self, station_id: int) -> Coroutine[Any, Any, StatsSet]:
        """Async version of :meth:`Tempest.stats`."""
        return self._send(self._stats(station_id))
