"""Named rows for the station statistics arrays."""

from pydantic import ConfigDict

from ._serializer import ArrayModel


class StatsRow[V](ArrayModel):
    """Layout shared by all statistics arrays, for days up to all time.

    The first value is not in the API docs.
    """

    # First local day of the period, as YYYY-MM-DD. For all time, the latest day.
    date: str | None = None

    # Pressure metrics (mb)
    pressure: V | None = None
    pressure_high: V | None = None
    pressure_low: V | None = None

    # Temperature metrics (°C)
    temperature: V | None = None
    temperature_high: V | None = None
    temperature_low: V | None = None

    # Humidity metrics (%)
    humidity: V | None = None
    humidity_high: V | None = None
    humidity_low: V | None = None

    # Lux metrics (lx)
    lux: V | None = None
    lux_high: V | None = None
    lux_low: V | None = None

    # UV metrics (index)
    uv: V | None = None
    uv_high: V | None = None
    uv_low: V | None = None

    # Solar radiation metrics (W/m²)
    solar_radiation: V | None = None
    solar_radiation_high: V | None = None
    solar_radiation_low: V | None = None

    # Wind metrics (m/s and °)
    wind_average: V | None = None  # m/s
    wind_gust: V | None = None  # m/s
    wind_lull: V | None = None  # m/s
    wind_direction: V | None = None  # degrees
    wind_interval: V | None = None

    # Lightning metrics
    strike_count: V | None = None
    strike_average_distance: V | None = None  # km

    # System metrics
    record_count: V | None = None
    battery: V | None = None

    # Precipitation metrics (mm)
    precipitation_accum_today: V | None = None  # mm
    precipitation_accum_final: V | None = None  # mm
    precipitation_minutes_today: V | None = None
    precipitation_minutes_final: V | None = None

    # Precipitation type: 0=none, 1=rain, 2=hail, 3=rain+hail
    precipitation_type: V | None = None

    # Precipitation analysis: 0=none, 1=Nearcast on, 2=Nearcast off
    precipitation_analysis_type: V | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        extra="ignore",
        str_strip_whitespace=True,
    )


class StatsValues(StatsRow[int | float]):
    """Statistics for one period, in metric units."""


class StatsDates(StatsRow[str]):
    """Local days on which a period's highs and lows occurred.

    Values without a single date, such as averages, are None.
    """


__all__ = ["StatsDates", "StatsValues"]
