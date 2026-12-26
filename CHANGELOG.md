# Changelog

All notable changes to this project will be documented in this file.

## v0.2.1

No changes to the SDK itself.

- Explain in the README which data a token gives access to, when to use the station or device methods, and that this is an unofficial project.
- Add a fuller description, more keywords and classifiers, and links to the package metadata.

## v0.2.0

This release has breaking changes. See [Upgrading from v0.1](README.md#upgrading-from-v01).

- Add `AsyncTempest`, which replaces `Tempest(asynchronous=True)`. `Tempest` is now sync only, so type checkers know the exact result of every method.
- Add named fields for observations, with `rows()`, and for statistics, with `days()`, `weeks()`, `months()`, `years()`, and `all_time()`.
- Add `obs_device_csv()`.
- Add the public modules `tempestwx.errors` and `tempestwx.models`.
- Add `http_client`, to use your own httpx2 client. It replaces the `transport` argument and the transport classes.
- Add a `timeout` setting, also available as `TEMPEST_TIMEOUT`.
- Add `get()`, for endpoints the SDK doesn't support yet. It replaces `send()`.
- Raise `NetworkError` or `RequestTimeoutError` if a request fails, instead of httpx2 exceptions. All errors now derive from `TempestError`.
- Raise `UnexpectedResponseError` instead of a Pydantic `ValidationError` if a response doesn't have the expected format.
- Rename the `start_time` and `end_time` arguments of `obs_station()` to `time_start` and `time_end`, as in `obs_device()`.
- Raise `ValueError` if `obs_station()` gets `time_end` without `time_start`. The API ignores it.
- Fix swapped `highest_temperature` and `lowest_temperature` in `TempestDailyObservation`, and replace its `timestamp` with `date`, which is what the API sends.
- Fix the fields of `StatsDay` being off by one for the arrays the API sends. It is now called `StatsValues`.
- Fix `TEMPEST_CONFIG_PATH` being ignored when set after the SDK is imported.
- Accept `default_unit_precip`, `default_unit_brightness`, `default_unit_solar_radiation`, and `default_unit_bucket_step_minutes` in `config.json`. Before, only the spelling `default_units_...` worked for these. It still does.
- Send a `tempestwx` User-Agent.
- Remove the unused `pydantic-settings` dependency.

## v0.1.1

- Fix `forecast()` and `obs_station()` ignoring the unit and bucket settings from `config.json`, `TEMPEST_DEFAULT_UNIT_*` variables, and `UnitsOverrides`. **If you have configured units, returned values will now be in those units.** Before, they were always metric.
- Fix `obs_station(units_precip="in")` returning millimeters.
- Fix `obs_station(obs_fields=...)` having no effect.
- Fix `obs_device()` ignoring `time_start` and `time_end` and always returning a whole day. Both must now be given together, and without `day_offset`.
- Fix a `KeyError` when iterating over enums such as `DeviceType` and `UnitsPrecip`.
- Raise `UnexpectedResponseError` when the API reports an error with HTTP 200, such as invalid forecast units.
- Raise `ValueError` instead of `KeyError` for invalid units.
- Add the `station` field to `BetterForecast`, so that `forecast()` no longer warns about an unknown attribute.
- Remove the `format` argument from `obs_device()`. Its only accepted value, `csv`, never worked.

## v0.1.0

- Require Python 3.14 or later. v0.0.8 is the last version that supports Python 3.11, 3.12, and 3.13.
- Test on Python 3.14 and 3.15.

## v0.0.8

- `ServiceUnavailableError` (503) now subclasses `ServerError` instead of `ClientError`.
- Add `GatewayTimeoutError` (504), a `ServerError`.
- Raise `UnexpectedResponseError` for redirects and for successful responses without a JSON object body. These previously returned `None` or raised a `TypeError`.
- Fix crashes on error responses with an unexpected body, and use the standard reason phrase when the API sends no message.
- Fix `Tempest.token_as()` changing the token of every client instead of only the one it is called on.
- Fix async calls created inside `Tempest.token_as()` but awaited after it ends using the wrong token. The token is now read when the call is made.
- Hide access tokens in the `repr()` of clients, tokens, and settings, and in the request attached to HTTP exceptions.
- Remove the `scope` attributes from `UnauthorisedError`. They were never set.

## v0.0.7

- Replace `httpx` with `httpx2`, the maintained continuation of httpx.
- TLS certificates are now verified against the operating system's trust store instead of the `certifi` bundle. Minimal Linux containers may need the `ca-certificates` package.
- `BadGatewayError` (502) now subclasses `ServerError` instead of `ClientError`.
- Fix a leaked synchronous HTTP client when constructing `Tempest(asynchronous=True)`.
- Update dependencies.

## v0.0.6

- Update dependencies.

## v0.0.5

- Enforce keyword-only arguments on API methods with optional parameters (`forecast`, `obs_station`, `obs_device`).
- Fix `None` placement in `Coroutine | None` return type annotations (`_http/base.py`, `_http/wrapper.py`).

## v0.0.4

- Fix incorrect parameter names in observations API call.

## v0.0.3

- Downgrade Python required version to 3.11.

## v0.0.2

- Fix GH Actions Release workflow.

## v0.0.1

- Initial open source version.
