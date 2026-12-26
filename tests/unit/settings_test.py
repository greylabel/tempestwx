"""Tests for the settings cascade and overrides."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from tempestwx import (
    Settings,
    Tempest,
    UnitsOverrides,
    load_settings,
    reload_settings,
)
from tempestwx.models import Bucket, UnitsDefault, UnitsTemp, UnitsWind


@pytest.fixture(autouse=True)
def _empty_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Hide the developer's own .env, config.json, and environment."""
    monkeypatch.chdir(tmp_path)
    for name in ("ACCESS_TOKEN", "API_URI", "CONFIG_PATH", "TIMEOUT"):
        monkeypatch.delenv(f"TEMPEST_{name}", raising=False)


def _write_config(path: Path, config: dict[str, Any]) -> None:
    path.write_text(json.dumps(config))


def test_defaults() -> None:
    settings = load_settings()
    assert settings.api_uri == "https://swd.weatherflow.com/swd/rest/"
    assert settings.token is None
    assert settings.timeout == 5
    assert settings.units == UnitsDefault()


def test_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEMPEST_ACCESS_TOKEN", "XYZ")
    monkeypatch.setenv("TEMPEST_API_URI", "https://example.test/api")
    monkeypatch.setenv("TEMPEST_TIMEOUT", "2.5")
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_BUCKET_STEP_MINUTES", "30")
    settings = load_settings()
    assert settings.token == "XYZ"
    assert settings.api_uri_normalized == "https://example.test/api/"
    assert settings.timeout == 2.5
    assert settings.units.bucket is Bucket.THIRTY


def test_config_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config = {
        "api_uri": "https://config.test/",
        "timeout": 9,
        "default_unit_temperature": "f",
        "default_unit_wind": "mph",
    }
    _write_config(tmp_path / "config.json", config)
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_WIND", "kts")
    settings = load_settings()
    assert settings.api_uri == "https://config.test/"
    assert settings.timeout == 9
    assert settings.units.units_temp == "f"
    assert settings.units.units_wind == "kts"


@pytest.mark.parametrize("prefix", ["default_unit", "default_units"])
def test_config_file_unit_keys(tmp_path: Path, prefix: str) -> None:
    config = {f"{prefix}_precip": "in", f"{prefix}_bucket_step_minutes": 5}
    _write_config(tmp_path / "config.json", config)
    units = load_settings().units
    assert (units.units_precip, units.bucket) == ("in", Bucket.FIVE)


def test_reload_finds_a_config_path_set_after_import(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert load_settings().timeout == 5
    _write_config(tmp_path / "other.json", {"timeout": 7})
    monkeypatch.setenv("TEMPEST_CONFIG_PATH", str(tmp_path / "other.json"))
    assert load_settings().timeout == 5
    assert reload_settings().timeout == 7


def test_invalid_values_are_ignored_or_rejected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "config.json").write_text("not json")
    monkeypatch.setenv("TEMPEST_DEFAULT_UNIT_BUCKET_STEP_MINUTES", "7")
    assert load_settings().units.bucket is Bucket.ONE
    monkeypatch.setenv("TEMPEST_TIMEOUT", "-1")
    with pytest.raises(ValidationError, match="timeout"):
        reload_settings()


def test_overrides() -> None:
    base = Settings(token="t")
    units = UnitsOverrides(temp=UnitsTemp.f)
    changed = base.with_overrides(timeout=1, units_overrides=units)
    assert (changed.token, changed.timeout) == ("t", 1)
    assert changed.units.units_temp is UnitsTemp.f
    assert changed.units.units_wind is UnitsWind.mps
    assert base == Settings(token="t")


def test_client_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEMPEST_ACCESS_TOKEN", "ABC123")
    with Tempest() as client, Tempest(token="OVERRIDE") as other:
        assert (client.token, other.token) == ("ABC123", "OVERRIDE")
