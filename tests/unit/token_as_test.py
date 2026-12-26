"""Tests for temporary token overrides."""

import asyncio

import httpx2
import pytest

from tempestwx import AsyncTempest, Tempest


def test_token_as_affects_only_its_client() -> None:
    with Tempest(token="a") as a, Tempest(token="b") as b:
        with a.token_as("temp") as same:
            assert same is a
            assert (a.token, b.token) == ("temp", "b")
            b.token = "b2"
        assert (a.token, b.token) == ("a", "b2")


def test_token_as_nests_and_restores_after_error() -> None:
    with Tempest(token="a") as client:
        with client.token_as("outer"):
            with pytest.raises(RuntimeError), client.token_as("inner"):
                assert client.token == "inner"
                raise RuntimeError
            assert client.token == "outer"
            client.token = "changed"
            assert client.token == "changed"
        assert client.token == "a"


def test_overlapping_overrides_do_not_clobber_each_other() -> None:
    with Tempest(token="a") as a, Tempest(token="b") as b:
        ctx_a, ctx_b = a.token_as("temp-a"), b.token_as("temp-b")
        ctx_a.__enter__()
        ctx_b.__enter__()
        ctx_a.__exit__(None, None, None)
        assert (a.token, b.token) == ("a", "temp-b")
        ctx_b.__exit__(None, None, None)
        assert (a.token, b.token) == ("a", "b")


@pytest.mark.asyncio
async def test_token_as_is_isolated_between_tasks() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(0)
        sent.append(request.headers["authorization"])
        return httpx2.Response(200, json={})

    sent: list[str] = []
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        client = AsyncTempest(token="base", http_client=http)

        async def call_as(token: str) -> None:
            with client.token_as(token):
                await client.stations()

        await asyncio.gather(call_as("one"), call_as("two"), client.stations())
    assert sorted(sent) == ["Bearer base", "Bearer one", "Bearer two"]


@pytest.mark.asyncio
async def test_async_call_keeps_token_from_when_it_was_created() -> None:
    sent: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.headers["authorization"])
        return httpx2.Response(200, json={})

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http:
        client = AsyncTempest(token="base", http_client=http)
        before = client.stations()
        with client.token_as("temp"):
            inside = client.stations()
            await before
        await inside
    assert sent == ["Bearer base", "Bearer temp"]
