"""Shared fixtures for the solat_my tests."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import State
from homeassistant.helpers import restore_state
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.solat_my.const import DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
MONTHLY_URL = "https://solat.my/api/monthly/{zone}/{month}?year={year}"
YEARLY_URL = "https://solat.my/api/yearly/{zone}/{year}"


def load_fixture_json(name: str) -> dict:
    """Read a saved API response from tests/fixtures."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/solat_my."""
    yield


@pytest.fixture(autouse=True)
def skip_skrin_solat_frontend():
    """Skip serving the Skrin Solat card: the test instance has no HTTP server."""
    with patch(
        "custom_components.solat_my._async_register_skrin_solat_frontend", AsyncMock()
    ):
        yield


@pytest.fixture
def restore_states(hass, hass_storage):
    """Load saved states from storage, as a start of Home Assistant does.

    The test kit's mock_restore_cache sets a private attribute that newer Home
    Assistant versions do not have, so it hides errors like the one in 1.0.17.
    """

    async def load(*states: State) -> None:
        now = dt_util.utcnow().isoformat()
        hass_storage[restore_state.STORAGE_KEY] = {
            "version": restore_state.STORAGE_VERSION,
            "key": restore_state.STORAGE_KEY,
            "data": [
                {"state": dict(state.as_dict()), "extra_data": None, "last_seen": now}
                for state in states
            ],
        }
        await restore_state.async_get(hass).async_load()

    return load


@pytest.fixture
def mock_api(aioclient_mock):
    """Serve saved October 2026 responses for SGR01 and SGR03, and no saved year."""
    for zone in ("SGR01", "SGR03"):
        aioclient_mock.get(
            MONTHLY_URL.format(zone=zone, month=10, year=2026),
            json=load_fixture_json(f"monthly_{zone}_2026_10.json"),
        )
        aioclient_mock.get(YEARLY_URL.format(zone=zone, year=2026), status=404)
    return aioclient_mock


@pytest.fixture
def config_entry(hass):
    """A Waktu Solat entry set up with zone SGR01."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Waktu Solat",
        data={"name": "Waktu Solat", "zone": "SGR01"},
        unique_id="waktu solat",
        minor_version=2,
    )
    entry.add_to_hass(hass)
    return entry
