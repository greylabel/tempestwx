# tempestwx

Python SDK for the [Tempest Home API](https://apidocs.tempestwx.com), with sync and async clients and typed results. Get observations, forecasts, and statistics from your [Tempest weather station](https://tempest.earth/tempest-home-weather-system/).

This is an unofficial project, not affiliated with or endorsed by WeatherFlow-Tempest, Inc.

## Installation

Requires Python 3.14+.

```bash
pip install tempestwx
```

## Usage

Create a personal access token in the [Tempest web app](https://tempestwx.com) under Settings > Data Authorizations, and set it as `TEMPEST_ACCESS_TOKEN` in the environment or in a `.env` file.

```python
from tempestwx import Tempest

with Tempest() as client:
    for station in client.stations().stations or []:
        print(station.station_id, station.name)

    forecast = client.forecast(station_id=12345, units_temp="f")
    if forecast.current_conditions:
        print(forecast.current_conditions.air_temperature)
```

Without a `with` block, call `client.close()` when you are done.

### Data access

A personal access token gives access to the stations you own, for personal, non-commercial use. For other people's public stations, you only get metadata. Commercial use needs a TempestOne subscription or an agreement with Tempest. See the [Remote Data Access Policy](https://apidocs.tempestwx.com/reference/remote-data-access-policy).

### Async

`AsyncTempest` has the same methods, but each has to be awaited:

```python
import asyncio

from tempestwx import AsyncTempest


async def main() -> None:
    async with AsyncTempest() as client:
        stations, forecast = await asyncio.gather(
            client.stations(),
            client.forecast(station_id=12345),
        )
        print(stations, forecast)


asyncio.run(main())
```

Without an `async with` block, call `await client.aclose()` when you are done.

### Methods

| Method | Returns | Units |
| --- | --- | --- |
| `stations()` | All stations on the account, with their devices | |
| `station(station_id)` | One station, with its devices | |
| `forecast(station_id)` | Current conditions, and daily and hourly forecasts | Configurable |
| `obs_station(station_id)` | Latest observation, or a time range with `time_start` and optionally `time_end` | Configurable |
| `obs_station_latest(station_id)` | Latest observation, with [derived](https://apidocs.tempestwx.com/reference/derived-metrics) and daily values | Metric |
| `obs_device(device_id)` | Observations of today, of another day with `day_offset`, or for a time range with `time_start` and `time_end` | Metric |
| `obs_device_csv(device_id)` | Same as `obs_device()`, as CSV text | Metric |
| `obs_device_latest(device_id)` | Latest observation, with a summary | Metric |
| `stats(station_id)` | Statistics for all days, weeks, months, and years | Metric |
| `get(path, params)` | JSON from an endpoint that the SDK doesn't support yet | |

A station is one or more devices at the same location. Use the station methods in most cases, because they return data from the sensors you chose as primary. Use the device methods if you need data from one specific device. See [Station vs. Device](https://apidocs.tempestwx.com/reference/station-vs-device).

Times are in epoch seconds (UTC). The `bucket` argument of `obs_station()` sets the minutes per observation, which also limits the time range: 1 minute (1 day), 5 minutes (5 days), 30 minutes (30 days), or 180 minutes (180 days).

### Results

Results are Pydantic models, available in `tempestwx.models`. Use `.model_dump()` to convert one to a `dict`. Every field can be `None`, because the API leaves out values that don't apply.

The API sends observations and statistics as arrays of numbers. Get them with named fields from `rows()`, or for statistics from `days()`, `weeks()`, `months()`, `years()`, and `all_time()`:

```python
from tempestwx import Tempest

with Tempest() as client:
    for observation in client.obs_station(station_id=12345).rows():
        print(observation.timestamp, observation.air_temp, observation.wind_avg)

    stats = client.stats(station_id=12345)
    for day in stats.days():
        print(day.date, day.temperature_high, day.temperature_low)

    # The days on which the all-time records were set
    if records := stats.all_time_dates():
        print(records.temperature_high, records.wind_gust)
```

### Errors

Failed calls raise an exception derived from `tempestwx.errors.TempestError`. Invalid arguments raise `ValueError` before anything is sent.

```python
from tempestwx import Tempest, errors

with Tempest() as client:
    try:
        forecast = client.forecast(station_id=12345)
    except errors.UnauthorisedError:
        print("The token is invalid, or can't access this station")
    except errors.HTTPError as exc:
        print("The API returned an error:", exc.response.status_code, exc)
    except errors.NetworkError as exc:
        print("Could not reach the API:", exc)
```

`RequestTimeoutError` is a `NetworkError`. `UnexpectedResponseError` is an `HTTPError`, for responses that the SDK can't use although their HTTP status isn't an error.

### Switching tokens

Use another token for some calls. This only affects this client, and the current thread or async task.

```python
from tempestwx import Tempest

with Tempest(token="first-token") as client:
    stations = client.stations()
    with client.token_as("second-token"):
        other_stations = client.stations()
```

### Custom HTTP client

Pass your own [httpx2](https://pypi.org/project/httpx2/) client for full control over connections, such as proxies, retries, or HTTP/2. The SDK then doesn't close it, and doesn't apply its `timeout` setting.

For example, to use HTTP/2, install `httpx2[http2]`, and pass an `httpx2.Client` to `Tempest` or an `httpx2.AsyncClient` to `AsyncTempest`:

```python
import httpx2

from tempestwx import Tempest

with httpx2.Client(http2=True, timeout=10) as http, Tempest(http_client=http) as client:
    stations = client.stations()
```

HTTP/2 mainly helps if you make many calls at the same time.

## Configuration

Settings come from these sources. Later ones take precedence:

1. Defaults
2. The JSON file at `TEMPEST_CONFIG_PATH`, or else `config.json` in the working directory
3. `.env` in the working directory
4. Environment variables
5. Arguments of `Tempest` and `AsyncTempest`

| Environment variable | `config.json` | Default |
| --- | --- | --- |
| `TEMPEST_ACCESS_TOKEN` | Not supported | |
| `TEMPEST_API_URI` | `api_uri` | `https://swd.weatherflow.com/swd/rest/` |
| `TEMPEST_TIMEOUT` | `timeout` | `5` (seconds) |
| `TEMPEST_DEFAULT_UNIT_TEMPERATURE` | `default_unit_temperature` | `c` |
| `TEMPEST_DEFAULT_UNIT_WIND` | `default_unit_wind` | `mps` |
| `TEMPEST_DEFAULT_UNIT_PRESSURE` | `default_unit_pressure` | `mb` |
| `TEMPEST_DEFAULT_UNIT_PRECIP` | `default_unit_precip` | `mm` |
| `TEMPEST_DEFAULT_UNIT_DISTANCE` | `default_unit_distance` | `km` |
| `TEMPEST_DEFAULT_UNIT_BUCKET_STEP_MINUTES` | `default_unit_bucket_step_minutes` | `1` |

The unit settings apply to `forecast()` and `obs_station()`, unless you pass units to the method. See [config.example.json](https://github.com/greylabel/tempestwx/blob/main/config.example.json) for an example file.

To change settings in code, derive them from the loaded ones:

```python
from tempestwx import Tempest, UnitsOverrides, load_settings
from tempestwx.models import UnitsTemp, UnitsWind

units = UnitsOverrides(temp=UnitsTemp.f, wind=UnitsWind.mph)
settings = load_settings().with_overrides(timeout=10, units_overrides=units)

with Tempest(settings=settings) as client:
    forecast = client.forecast(station_id=12345)
```

Settings are loaded once. Call `reload_settings()` to pick up later changes.

## Upgrading from v0.1

- Replace `Tempest(asynchronous=True)` with `AsyncTempest()`.
- Replace `transport=SyncTransport(client=...)` with `http_client=...`.
- Rename `start_time` and `end_time` to `time_start` and `time_end` in calls to `obs_station()`.
- Import exceptions from `tempestwx.errors`, and models from `tempestwx.models`.
- Catch `errors.NetworkError` instead of `httpx2.RequestError`, and `errors.RequestTimeoutError` instead of `httpx2.TimeoutException`.
- Replace `client.send(...)` with `client.get(path, params)`.
- If you use `TempestDailyObservation`, `highest_temperature` and `lowest_temperature` are no longer swapped, and `timestamp` is now `date`.
- `StatsDay` is now `StatsValues`, and starts with `date`. Get it from `stats.days()`.

## Development

```bash
uv sync
uv run just check       # all checks that need no network
uv run just check-live  # tests against the live API, using your access token
```

## Roadmap

- OAuth sign-in, planned for a 1.x release
- WebSocket feed, local UDP broadcasts, and the TempestOne API, possibly in 2.x
- Standalone documentation
