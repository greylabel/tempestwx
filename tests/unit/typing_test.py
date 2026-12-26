"""Typical user code. mypy checks the types in assert_type() as part of the suite."""

import asyncio
from typing import assert_type

import httpx2

from tempestwx import AsyncTempest, Tempest, models


def test_sync_types() -> None:
    mock = httpx2.MockTransport(lambda _: httpx2.Response(200, json={}))
    with (
        httpx2.Client(transport=mock) as http,
        Tempest("t", http_client=http) as client,
    ):
        assert_type(client, Tempest)
        assert_type(client.stations(), models.StationSet)
        assert_type(client.forecast(1, units_temp="f"), models.BetterForecast)
        assert_type(client.obs_device(1).rows(), list[models.DeviceRow])
        assert_type(client.stats(1).days(), list[models.StatsValues])


def test_async_types() -> None:
    async def run() -> None:
        mock = httpx2.MockTransport(lambda _: httpx2.Response(200, json={}))
        async with (
            httpx2.AsyncClient(transport=mock) as http,
            AsyncTempest("t", http_client=http) as client,
        ):
            assert_type(client, AsyncTempest)
            assert_type(await client.stations(), models.StationSet)
            observation = await client.obs_station(1)
            assert_type(observation.rows(), list[models.StationObservationRow])

    asyncio.run(run())
