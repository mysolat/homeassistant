"""Migrate a 1.0.16 entry on the installed Home Assistant, without the test kit.

The test kit can stay months behind Home Assistant and does not load on a newer
release. This script loads the files that a real start reads, so it finds a
migration error like the one in 1.0.17. It needs no network.

Run it from the repository root: python tests/newest/check_migration.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path

import homeassistant  # noqa: F401  First: 2026.12 must load before httpx does.
from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries
from homeassistant.const import __version__
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

ROOT = Path(__file__).parents[2]
ENTRY_ID = "entry1"
NOW = "2027-01-01T00:00:00+00:00"


def write_store(config: Path, key: str, version: int, minor_version: int, data) -> None:
    """Write one file of .storage."""
    store = {"version": version, "minor_version": minor_version, "key": key, "data": data}
    (config / ".storage" / key).write_text(json.dumps(store))


def write_config(config: Path) -> None:
    """Write an entry as 1.0.16 saved it. Its Zon entity last showed another zone."""
    (config / ".storage").mkdir()
    (config / "custom_components").symlink_to(ROOT / "custom_components")
    entry = {
        "entry_id": ENTRY_ID, "domain": "solat_my", "title": "Rumah", "unique_id": "rumah",
        "version": 1, "minor_version": 1, "data": {"name": "Rumah", "zone": "JHR01"},
        "options": {}, "source": "user", "disabled_by": None, "discovery_keys": {},
        "pref_disable_new_entities": False, "pref_disable_polling": False, "subentries": [],
        "created_at": NOW, "modified_at": NOW,
    }
    write_store(config, "core.config_entries", 1, 5, {"entries": [entry]})
    state = {
        "entity_id": "select.rumah_zon", "state": "JHR02", "attributes": {},
        "last_changed": NOW, "last_updated": NOW,
    }
    write_store(
        config, "core.restore_state", 1, 1, [{"state": state, "extra_data": None, "last_seen": NOW}]
    )


async def migrate(config: Path) -> str | None:
    """Return what went wrong, or None."""
    hass = HomeAssistant(str(config))
    try:
        hass.config_entries = ConfigEntries(hass, {})
        loader.async_setup(hass)
        await bootstrap.async_load_base_functionality(hass)
        entry = hass.config_entries.async_get_entry(ENTRY_ID)
        # Registered here, as its saved format changes between versions.
        er.async_get(hass).async_get_or_create(
            "select", "solat_my", f"{ENTRY_ID}_zon", config_entry=entry,
            suggested_object_id="rumah_zon",
        )
        await hass.async_block_till_done()
        # Loads the config flow, which holds the version to migrate to.
        integration = await loader.async_get_integration(hass, "solat_my")
        await integration.async_get_platform("config_flow")
        if not await entry.async_migrate(hass):
            return "async_migrate returned False"
        if entry.minor_version != 2:
            return f"the entry has minor version {entry.minor_version}, not 2"
        if entry.data["zone"] != "JHR02":
            return f"the entry has zone {entry.data['zone']}, not the restored JHR02"
        return None
    finally:
        await hass.async_stop(force=True)


def main() -> int:
    """Run the check."""
    with tempfile.TemporaryDirectory() as directory:
        config = Path(directory)
        write_config(config)
        error = asyncio.run(migrate(config))
    print(f"Home Assistant {__version__}: {error or 'migration works'}")
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
