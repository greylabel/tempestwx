"""Result types, observation rows, and unit enums.

Some fields are missing from the API documentation but present in live responses.
All fields are optional, because the API leaves out values that don't apply.
"""

from ._models._serializer import UnknownModelAttributeWarning
from ._models.better_forecast import BetterForecast
from ._models.better_forecast_current_conditions import BetterForecastCurrentConditions
from ._models.better_forecast_daily_forecast import BetterForecastDailyForecast
from ._models.better_forecast_forecast import BetterForecastForecast
from ._models.better_forecast_hourly_forecast import BetterForecastHourlyForecast
from ._models.better_forecast_station import BetterForecastStation
from ._models.better_forecast_units import BetterForecastUnits
from ._models.device import Device, DeviceType
from ._models.device_meta import DeviceMeta
from ._models.device_observation import DeviceObservation, DeviceRow
from ._models.device_observation_summary import DeviceObservationSummary
from ._models.device_settings import DeviceSettings
from ._models.obs_air import AirObservation
from ._models.obs_air_ext import AirDailyObservation
from ._models.obs_sky import SkyObservation
from ._models.obs_sky_ext import SkyDailyObservation
from ._models.obs_st import TempestObservation
from ._models.obs_st_ext import TempestDailyObservation
from ._models.observation import Observation
from ._models.station import Station, StationCapabilities, StationCapability
from ._models.station_item import StationItem
from ._models.station_meta import StationMeta
from ._models.station_observation_latest import StationObservationLatest
from ._models.station_observation_row import StationObservationRow
from ._models.station_observations import StationObservation
from ._models.station_set import StationSet
from ._models.station_units import StationUnits
from ._models.stats_row import StatsDates, StatsValues
from ._models.stats_set import StatsSet
from ._models.status import Status
from ._models.units_default import (
    Bucket,
    Conditions,
    Environment,
    Icon,
    PrecipIcon,
    PrecipType,
    PressureTrend,
    UnitsAirDensity,
    UnitsBrightness,
    UnitsDefault,
    UnitsDirection,
    UnitsDistance,
    UnitsOther,
    UnitsPrecip,
    UnitsPressure,
    UnitsSolarRadiation,
    UnitsTemp,
    UnitsWind,
)

__all__ = [
    "AirDailyObservation",
    "AirObservation",
    "BetterForecast",
    "BetterForecastCurrentConditions",
    "BetterForecastDailyForecast",
    "BetterForecastForecast",
    "BetterForecastHourlyForecast",
    "BetterForecastStation",
    "BetterForecastUnits",
    "Bucket",
    "Conditions",
    "Device",
    "DeviceMeta",
    "DeviceObservation",
    "DeviceObservationSummary",
    "DeviceRow",
    "DeviceSettings",
    "DeviceType",
    "Environment",
    "Icon",
    "Observation",
    "PrecipIcon",
    "PrecipType",
    "PressureTrend",
    "SkyDailyObservation",
    "SkyObservation",
    "Station",
    "StationCapabilities",
    "StationCapability",
    "StationItem",
    "StationMeta",
    "StationObservation",
    "StationObservationLatest",
    "StationObservationRow",
    "StationSet",
    "StationUnits",
    "StatsDates",
    "StatsSet",
    "StatsValues",
    "Status",
    "TempestDailyObservation",
    "TempestObservation",
    "UnitsAirDensity",
    "UnitsBrightness",
    "UnitsDefault",
    "UnitsDirection",
    "UnitsDistance",
    "UnitsOther",
    "UnitsPrecip",
    "UnitsPressure",
    "UnitsSolarRadiation",
    "UnitsTemp",
    "UnitsWind",
    "UnknownModelAttributeWarning",
]
