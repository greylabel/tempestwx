# Changelog

All notable changes to this project will be documented in this file.

## v0.0.7

- Replace `httpx` with `httpx2`, the maintained continuation of httpx.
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
