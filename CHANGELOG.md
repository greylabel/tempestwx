# Changelog

All notable changes to this project will be documented in this file.

## Unreleased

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
