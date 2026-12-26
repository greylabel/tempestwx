"""Observations API endpoint implementation.

This module provides access to historical and real-time weather observation data
from Tempest Weather stations and devices. It supports querying observations by:

- Station ID (aggregated multi-device data with time ranges)
- Device ID (raw device-level measurements)
- Latest observations (most recent readings for a station)

Observations include metrics like temperature, humidity, wind speed, pressure,
and precipitation. Data can be filtered by time range, bucketed by intervals,
and customized with unit preferences.

API Reference:
    - Station observations: https://apidocs.tempestwx.com/reference/get_observations-stn-station-id-1
    - Device observations: https://apidocs.tempestwx.com/reference/getobservationsbydeviceid
    - Latest observations: https://apidocs.tempestwx.com/reference/getstationobservation

Classes:
    TempestObservations: Client for retrieving weather observation data.
"""

import re as _re

from tempestwx._client.base import TempestBase
from tempestwx._client.decorators import make_request
from tempestwx._client.processor import model_instance
from tempestwx._models.device_observation import DeviceObservation
from tempestwx._models.station_observation_latest import (
    StationObservationLatest,
)
from tempestwx._models.station_observations import StationObservation
from tempestwx._models.units_default import (
    Bucket,
    UnitsDistance,
    UnitsPrecip,
    UnitsPressure,
    UnitsTemp,
    UnitsWind,
)


class TempestObservations(TempestBase):
    """Observations API endpoints."""

    @make_request(model_instance(StationObservation))
    def obs_station(
        self,
        station_id: int,
        *,
        start_time: int | None = None,
        end_time: int | None = None,
        bucket: Bucket | int | None = None,
        obs_fields: str = "",  # comma-separated observation field names
        units_temp: UnitsTemp | str | None = None,
        units_wind: UnitsWind | str | None = None,
        units_pressure: UnitsPressure | str | None = None,
        units_precip: UnitsPrecip | str | None = None,
        units_distance: UnitsDistance | str | None = None,
    ) -> StationObservation:
        """Get observations for a station (historical / range query).

        Wrapper for Tempest Weather API endpoint:
        https://apidocs.tempestwx.com/reference/get_observations-stn-station-id-1

        Args:
            station_id: Unique station identifier. Must be a positive integer.
            start_time: Unix epoch seconds (UTC) for the beginning of the time range. If
                provided must be > 0 and (if ``end_time`` given) <= ``end_time``.
            end_time: Unix epoch seconds (UTC) for the end of the time range. If
                provided must be > 0 and (if ``start_time`` given) >=
                ``start_time``.
            bucket: Aggregation bucket size (minutes) accepted by the API. May be
                either a ``Bucket`` enum member or its underlying integer value.
                Defaults to the client's settings. Allowed values: 1, 5, 30, 180.
            obs_fields: Comma separated list of observation field names to limit the
                response (e.g. "air_temp,wind_avg"). Use the names the API returns
                in ``ob_fields``. The API always includes ``timestamp`` and
                ``report_interval``. An empty string requests all fields.
            units_temp: Temperature units (allowed: 'c', 'f').
                Defaults to the client's settings.
            units_wind: Wind units (allowed: 'mph', 'kph', 'kts', 'mps', 'bft',
                'lfm'). Defaults to the client's settings.
            units_pressure: Pressure units (allowed: 'mb', 'inhg', 'mmhg', 'hpa').
                Defaults to the client's settings.
            units_precip: Precipitation units (allowed: 'mm', 'cm', 'in').
                Defaults to the client's settings.
            units_distance: Distance units (allowed: 'km', 'mi').
                Defaults to the client's settings.

        Returns:
            Station observations.

        Raises:
            ValueError: If any validation fails (invalid station_id, time range, bucket,
                units or obs_fields).
        """
        if station_id <= 0:
            raise ValueError("station_id must be a positive integer.")

        # Validate time range
        if start_time is not None and start_time <= 0:
            raise ValueError("start_time must be a positive Unix epoch seconds value.")
        if end_time is not None and end_time <= 0:
            raise ValueError("end_time must be a positive Unix epoch seconds value.")
        if start_time is not None and end_time is not None and start_time > end_time:
            raise ValueError("start_time cannot be greater than end_time.")

        validated_bucket = self._validate_enum_param(
            "bucket", self.settings.units.bucket if bucket is None else bucket, Bucket
        )

        # Basic obs_fields validation
        if obs_fields:
            raw_fields = [f.strip() for f in obs_fields.split(",") if f.strip()]
            if not raw_fields:
                raise ValueError("obs_fields provided but no valid field names parsed.")

            # Accept simple snake_case alphanum + underscore names
            invalid = [f for f in raw_fields if not _re.fullmatch(r"[a-z0-9_]+", f)]
            if invalid:
                raise ValueError(
                    "Invalid field name(s) in obs_fields: "
                    f"{invalid}. Field names must be snake_case alphanumeric."
                )
            obs_fields = ",".join(raw_fields)

        return self._get(  # type: ignore[no-any-return]
            f"observations/stn/{station_id}",
            time_start=start_time,
            time_end=end_time,
            bucket=validated_bucket.value,
            ob_fields=obs_fields or None,  # the API ignores 'obs_fields'
            **self._unit_params(
                units_temp=units_temp,
                units_wind=units_wind,
                units_pressure=units_pressure,
                units_precip=units_precip,
                units_distance=units_distance,
            ),
        )

    @make_request(model_instance(DeviceObservation))
    def obs_device(
        self,
        device_id: int,
        *,
        day_offset: int | None = None,
        time_start: int | None = None,
        time_end: int | None = None,
    ) -> DeviceObservation:
        """Get observations for a specific device (e.g., Tempest sensor).

        Wrapper for Tempest Weather API endpoint:
        https://apidocs.tempestwx.com/reference/getobservationsbydeviceid

        Args:
            device_id: Unique device identifier. Must be positive.
            day_offset: Number of days ago, as a whole UTC day (0 for today, 1 for
                yesterday). Defaults to today if no time range is given. Can't be
                combined with a time range.
            time_start: Unix epoch seconds (UTC) for the beginning of the time range.
                Must be > 0 and <= ``time_end``. Requires ``time_end``.
            time_end: Unix epoch seconds (UTC) for the end of the time range. Requires
                ``time_start``. Longer ranges return less frequent observations.

        Returns:
            Device observations.

        Raises:
            ValueError: If any input parameter fails validation.
        """
        if device_id <= 0:
            raise ValueError("device_id must be a positive integer.")

        if time_start is not None and time_start <= 0:
            raise ValueError("time_start must be a positive Unix epoch seconds value.")
        if time_end is not None and time_end <= 0:
            raise ValueError("time_end must be a positive Unix epoch seconds value.")
        if time_start is not None and time_end is not None and time_start > time_end:
            raise ValueError("time_start cannot be greater than time_end.")
        # Given only one bound, the API ignores it and returns the latest observation.
        if (time_start is None) != (time_end is None):
            raise ValueError("time_start and time_end must be provided together.")
        if day_offset is not None and day_offset < 0:
            raise ValueError("day_offset must not be negative.")
        if time_start is None:
            day_offset = day_offset or 0
        elif day_offset is not None:
            # The API ignores the time range if day_offset is also sent.
            raise ValueError("day_offset cannot be combined with a time range.")

        return self._get(  # type: ignore[no-any-return]
            f"observations/device/{device_id}",
            day_offset=day_offset,
            time_start=time_start,
            time_end=time_end,
        )

    @make_request(model_instance(StationObservationLatest))
    def obs_station_latest(
        self,
        station_id: int,
    ) -> StationObservationLatest:
        """Get the latest observation snapshot for a station.

        Wrapper for Tempest Weather API endpoint:
        https://apidocs.tempestwx.com/reference/getstationobservation

        Args:
            station_id: Unique station identifier. Must be positive.

        Returns:
            Latest station observation. The API always sends the readings in
            metric units (c, mps, mb, mm, km). ``station_units`` holds the station
            owner's display preferences, not the units of the readings.

        Raises:
            ValueError: If ``station_id`` is invalid.
        """
        if station_id <= 0:
            raise ValueError("station_id must be a positive integer.")

        return self._get(f"observations/station/{station_id}")  # type: ignore[no-any-return]
