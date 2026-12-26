"""Synchronous Tempest client."""

from collections.abc import Mapping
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


class Tempest(BaseClient):
    """Client for the Tempest Home API.

    For use with asyncio, see :class:`AsyncTempest`.

    All methods raise :class:`ValueError` for invalid arguments, and an exception
    derived from :class:`tempestwx.errors.TempestError` if the call fails.

    Args:
        token: Access token. Defaults to the one in the settings, which normally
            comes from TEMPEST_ACCESS_TOKEN.
        http_client: Custom HTTP client, for example to use a proxy or HTTP/2. You
            are responsible for closing it, and the timeout in the settings does
            not apply to it.
        settings: Settings to use instead of those from :func:`load_settings`.

    Example:
        >>> with Tempest() as client:
        ...     stations = client.stations()
        ...     forecast = client.forecast(station_id=12345)
    """

    def __init__(
        self,
        token: str | None = None,
        *,
        http_client: httpx2.Client | None = None,
        settings: Settings | None = None,
    ) -> None:
        super().__init__(token, settings)
        self._owns_http = http_client is None
        self._http = http_client or httpx2.Client(**self._http_options())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the HTTP client, unless it was passed as ``http_client``."""
        if self._owns_http:
            self._http.close()

    def _send[T](self, call: Call[T]) -> T:
        request = self._build_request(self._http, call)
        try:
            response = self._http.send(request)
        except httpx2.RequestError as exc:
            raise network_error(exc, request) from exc
        return call.parse(response)

    def get(self, path: str, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Call an endpoint that the SDK doesn't support yet.

        Args:
            path: Path relative to the API base URI, such as "stations".
            params: Query parameters. Those that are None are left out.

        Returns:
            The JSON object in the response.
        """
        return self._send(self._get(path, params))

    def stations(self) -> StationSet:
        """Get all stations on the account, with their devices."""
        return self._send(self._stations())

    def station(self, station_id: int) -> StationSet:
        """Get a single station, with its devices.

        Args:
            station_id: ID of the station.
        """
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
    ) -> BetterForecast:
        """Get current conditions and the forecast for a station.

        Units default to those in the client's settings.

        Args:
            station_id: ID of the station.
            units_temp: 'c' or 'f'.
            units_wind: 'mph', 'kph', 'kts', 'mps', 'bft' or 'lfm'.
            units_pressure: 'mb', 'inhg', 'mmhg' or 'hpa'.
            units_precip: 'mm', 'cm' or 'in'.
            units_distance: 'km' or 'mi'.
        """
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
        time_start: int | None = None,
        time_end: int | None = None,
        bucket: Bucket | int | None = None,
        obs_fields: str = "",
        units_temp: UnitsTemp | str | None = None,
        units_wind: UnitsWind | str | None = None,
        units_pressure: UnitsPressure | str | None = None,
        units_precip: UnitsPrecip | str | None = None,
        units_distance: UnitsDistance | str | None = None,
    ) -> StationObservation:
        """Get a station's observations for a time range.

        Without a time range, only the latest observation is returned. Units and
        the bucket default to those in the client's settings.

        Args:
            station_id: ID of the station.
            time_start: Start of the range, in epoch seconds (UTC).
            time_end: End of the range, in epoch seconds (UTC). Defaults to now.
                Requires ``time_start``.
            bucket: Minutes per observation: 1, 5, 30 or 180. The API limits the
                range to 1, 5, 30 or 180 days respectively.
            obs_fields: Comma-separated fields to return, such as
                "air_temp,wind_avg". The names are those in ``ob_fields`` of the
                result. The API leaves out names it doesn't know, and always adds
                ``timestamp`` and ``report_interval``. Defaults to all fields.
            units_temp: 'c' or 'f'.
            units_wind: 'mph', 'kph', 'kts', 'mps', 'bft' or 'lfm'.
            units_pressure: 'mb', 'inhg', 'mmhg' or 'hpa'.
            units_precip: 'mm', 'cm' or 'in'.
            units_distance: 'km' or 'mi'.

        Returns:
            Observations as arrays in ``obs``, and with named fields from ``rows()``.
        """
        units = {
            "units_temp": units_temp,
            "units_wind": units_wind,
            "units_pressure": units_pressure,
            "units_precip": units_precip,
            "units_distance": units_distance,
        }
        call = self._obs_station(
            station_id,
            time_start=time_start,
            time_end=time_end,
            bucket=bucket,
            obs_fields=obs_fields,
            units=units,
        )
        return self._send(call)

    def obs_station_latest(self, station_id: int) -> StationObservationLatest:
        """Get a station's latest observation, with derived and daily values.

        The API always sends the readings in metric units (c, mps, mb, mm, km).
        ``station_units`` holds the station owner's display preferences, not the
        units of the readings.

        Args:
            station_id: ID of the station.
        """
        return self._send(self._obs_station_latest(station_id))

    def obs_device(
        self,
        device_id: int,
        *,
        day_offset: int | None = None,
        time_start: int | None = None,
        time_end: int | None = None,
    ) -> DeviceObservation:
        """Get a device's observations for a day or a time range, in metric units.

        Without a day or time range, today's observations are returned.

        Args:
            device_id: ID of a Tempest, AIR or SKY device. Hubs have no observations.
            day_offset: Number of days ago, as a whole UTC day. 0 is today. Can't be
                combined with a time range.
            time_start: Start of the range, in epoch seconds (UTC). Requires
                ``time_end``.
            time_end: End of the range, in epoch seconds (UTC). Requires
                ``time_start``.

        Returns:
            Observations as arrays in ``obs``, and with named fields from ``rows()``.
            The longer the range, the less frequent the observations. Very long
            ranges return daily summaries.
        """
        return self._send(self._obs_device(device_id, day_offset, time_start, time_end))

    def obs_device_csv(
        self,
        device_id: int,
        *,
        day_offset: int | None = None,
        time_start: int | None = None,
        time_end: int | None = None,
    ) -> str:
        """Get a device's observations as CSV text, with a header row.

        Takes the same arguments as :meth:`obs_device`.

        Args:
            device_id: ID of a Tempest, AIR or SKY device.
            day_offset: Number of days ago, as a whole UTC day. 0 is today.
            time_start: Start of the range, in epoch seconds (UTC).
            time_end: End of the range, in epoch seconds (UTC).
        """
        call = self._obs_device_csv(device_id, day_offset, time_start, time_end)
        return self._send(call)

    def obs_device_latest(self, device_id: int) -> DeviceObservation:
        """Get a device's latest observation, in metric units.

        Unlike :meth:`obs_device`, the result includes a ``summary``.

        Args:
            device_id: ID of a Tempest, AIR or SKY device.
        """
        return self._send(self._obs_device_latest(device_id))

    def stats(self, station_id: int) -> StatsSet:
        """Get statistics for all days, weeks, months and years of a station.

        Args:
            station_id: ID of the station.

        Returns:
            Statistics as arrays, and with named fields from ``days()``, ``weeks()``,
            ``months()``, ``years()`` and ``all_time()``. All are in metric units.
        """
        return self._send(self._stats(station_id))
