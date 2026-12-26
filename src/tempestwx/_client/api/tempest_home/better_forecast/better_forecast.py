"""Better Forecast API endpoint implementation.

This module provides access to the Tempest Weather "Better Forecast" API,
which delivers AI-enhanced weather forecasts tailored to station locations.
Forecasts include current conditions, hourly predictions, and daily summaries
with customizable unit preferences.

API Reference:
    https://apidocs.tempestwx.com/reference/get_better-forecast

Classes:
    TempestBetterForecast: Client for retrieving enhanced weather forecasts.
"""

from tempestwx._client.base import TempestBase
from tempestwx._client.decorators import make_request
from tempestwx._client.processor import model_instance
from tempestwx._models.better_forecast import BetterForecast
from tempestwx._models.units_default import (
    UnitsDistance,
    UnitsPrecip,
    UnitsPressure,
    UnitsTemp,
    UnitsWind,
)


class TempestBetterForecast(TempestBase):
    """Better Forecast API endpoints."""

    @make_request(model_instance(BetterForecast))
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
        """Get current conditions and Better Forecast data for a station.

        Wrapper for Tempest Weather API endpoint:
        https://apidocs.tempestwx.com/reference/get_better-forecast

        Args:
            station_id: Unique station identifier. Must be a positive integer.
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
            Current conditions plus Better Forecast.

        Raises:
            ValueError: If ``station_id`` is invalid or any unit parameter fails enum
                validation.
        """
        if station_id <= 0:
            raise ValueError("station_id must be a positive integer.")

        return self._get(  # type: ignore[no-any-return]
            "better_forecast",
            station_id=station_id,
            **self._unit_params(
                units_temp=units_temp,
                units_wind=units_wind,
                units_pressure=units_pressure,
                units_precip=units_precip,
                units_distance=units_distance,
            ),
        )
