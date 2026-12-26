import asyncio
from collections.abc import Generator
from typing import Any

import httpx2
import pytest

from tempestwx import AsyncTempest, Settings, Tempest, load_settings


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> Generator[None]:
    """Ensure a fresh Settings instance for every test.

    Clears the memoized load_settings cache before and after each test so
    environment changes (via monkeypatch or .env updates) are respected
    consistently and don't leak across tests.
    """
    # Clear memoized settings before each test so first load reflects test's env
    load_settings.cache_clear()
    try:
        yield
    finally:
        # Clear after test to avoid leaking into subsequent tests
        load_settings.cache_clear()


class FakeApi:
    """Calls a client method against a fake API, and records the requests."""

    def __init__(self, *, asynchronous: bool) -> None:
        """Choose the client to use."""
        self.asynchronous = asynchronous
        self.settings = Settings(token="secret-token")
        self.requests: list[httpx2.Request] = []
        self.reply: httpx2.Response | Exception = httpx2.Response(200, json={})

    @property
    def params(self) -> dict[str, str]:
        """Query parameters of the last request."""
        return dict(self.requests[-1].url.params)

    def call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        """Call a method of the client and return its result."""
        mock = httpx2.MockTransport(self._handle)
        if not self.asynchronous:
            with httpx2.Client(transport=mock) as http:
                client = Tempest(http_client=http, settings=self.settings)
                return getattr(client, method)(*args, **kwargs)

        async def run() -> Any:
            async with httpx2.AsyncClient(transport=mock) as http:
                client = AsyncTempest(http_client=http, settings=self.settings)
                return await getattr(client, method)(*args, **kwargs)

        return asyncio.run(run())

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture(params=["sync", "async"])
def api(request: pytest.FixtureRequest) -> FakeApi:
    """Fake API for a test that runs with both clients."""
    return FakeApi(asynchronous=request.param == "async")
