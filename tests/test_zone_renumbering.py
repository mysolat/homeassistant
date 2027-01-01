"""Tests for JAKIM's 2027 renumbering of the Selangor and Sarawak zones."""
from __future__ import annotations

import json

import pytest
from homeassistant.core import State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.solat_my.const import DOMAIN, RENUMBERED_ZONES, ZONES

from .conftest import FIXTURES, MONTHLY_URL, YEARLY_URL, load_fixture_json

DETECT_URL = "https://solat.my/api/detect"
NOW = "2026-10-30T10:00:00+08:00"


@pytest.fixture(autouse=True)
def every_zone(aioclient_mock, freezer):
    """Serve the same October for every zone."""
    freezer.move_to(NOW)
    month = load_fixture_json("monthly_SGR01_2026_10.json")
    for zone in ZONES:
        aioclient_mock.get(
            MONTHLY_URL.format(zone=zone, month=10, year=2026), json={**month, "zone": zone}
        )
        aioclient_mock.get(YEARLY_URL.format(zone=zone, year=2026), status=404)


def _old_entry(hass, zone: str, **kwargs) -> MockConfigEntry:
    """An entry as version 1.0.16 saved it."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Rumah", data={"name": "Rumah", "zone": zone}, **kwargs
    )
    entry.add_to_hass(hass)
    return entry


async def _set_up(hass, entry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _detects(aioclient_mock) -> int:
    return sum(str(call[1]).startswith(DETECT_URL) for call in aioclient_mock.mock_calls)


def _issue(hass, entry):
    return ir.async_get(hass).async_get_issue(DOMAIN, f"zone_renumbered_{entry.entry_id}")


def _shown_zone(hass) -> str:
    return hass.states.get("select.rumah_zon").state


@pytest.mark.parametrize(
    ("old", "home"),
    [
        ("SWK08", "SWK12"),  # Kuching
        ("SGR03", "SGR08"),  # Klang
        ("SGR01", "SGR02"),  # Gombak
        ("SWK04", "SWK08"),  # Sibu
        ("SGR03", "SGR03"),  # Shah Alam, which the old label put in SGR03
    ],
)
async def test_zone_moves_with_the_home_location(hass, aioclient_mock, old, home) -> None:
    """A home inside a zone that the old code was split into moves the entry there."""
    aioclient_mock.get(DETECT_URL, json={"zone": home})
    entry = _old_entry(hass, old)

    await _set_up(hass, entry)

    assert entry.data == {"name": "Rumah", "zone": home}
    assert _shown_zone(hass) == home
    assert hass.states.get("sensor.rumah_subuh").attributes["zone"] == home
    assert _issue(hass, entry) is None


async def test_zone_moves_only_once(hass, aioclient_mock) -> None:
    """Sibu moves from SWK04 to SWK08, itself an old code. A restart must not move it on."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SWK08"})
    entry = _old_entry(hass, "SWK04")
    await _set_up(hass, entry)

    aioclient_mock.clear_requests()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await _set_up(hass, entry)

    assert entry.data["zone"] == "SWK08"
    assert _detects(aioclient_mock) == 0


async def test_old_restored_state_does_not_undo_the_move(
    hass, aioclient_mock, restore_states
) -> None:
    """The Zon entity last showed SWK08. The move to SWK12 stays."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SWK12"})
    entry = _old_entry(hass, "SWK08")
    er.async_get(hass).async_get_or_create(
        "select", DOMAIN, f"{entry.entry_id}_zon", config_entry=entry, suggested_object_id="rumah_zon"
    )
    await restore_states(State("select.rumah_zon", "SWK08"))

    await _set_up(hass, entry)

    assert entry.data["zone"] == "SWK12"
    assert _shown_zone(hass) == "SWK12"


async def test_zone_kept_only_in_restored_state_moves_too(
    hass, aioclient_mock, restore_states
) -> None:
    """Before 1.0.6 only the Zon entity knew a changed zone."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SWK12"})
    entry = _old_entry(hass, "SGR01")
    er.async_get(hass).async_get_or_create(
        "select", DOMAIN, f"{entry.entry_id}_zon", config_entry=entry, suggested_object_id="rumah_zon"
    )
    await restore_states(State("select.rumah_zon", "SWK08"))

    await _set_up(hass, entry)

    assert entry.data["zone"] == "SWK12"


@pytest.mark.parametrize(
    "reply",
    [
        {"json": {"zone": "SGR08"}},  # the entry follows another place
        {"json": {"zone": "ZZZ99"}},
        {"status": 404},  # home location outside Malaysia
        {"exc": TimeoutError()},
    ],
)
async def test_notice_when_the_home_does_not_settle_it(hass, aioclient_mock, reply) -> None:
    """The zone stays, with a notice, when the home location cannot tell."""
    aioclient_mock.get(DETECT_URL, **reply)
    entry = _old_entry(hass, "SWK08")

    await _set_up(hass, entry)

    assert entry.data["zone"] == "SWK08"
    issue = _issue(hass, entry)
    assert issue.is_fixable
    assert issue.translation_placeholders == {"name": "Rumah", "zone": "SWK08"}


async def test_next_start_tries_again_after_an_offline_one(hass, aioclient_mock) -> None:
    """The entry stays marked, so a later start can still move it."""
    aioclient_mock.get(DETECT_URL, exc=TimeoutError())
    entry = _old_entry(hass, "SWK08")
    await _set_up(hass, entry)
    assert _issue(hass, entry)

    aioclient_mock._mocks = [m for m in aioclient_mock._mocks if "detect" not in str(m._url)]
    aioclient_mock.get(DETECT_URL, json={"zone": "SWK12"})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.data["zone"] == "SWK12"
    assert _issue(hass, entry) is None


@pytest.mark.parametrize("option", ["SWK12", "SWK08"])
async def test_choosing_a_zone_clears_the_notice(hass, aioclient_mock, option) -> None:
    """Any choice in the Zon entity counts, even the code already shown."""
    aioclient_mock.get(DETECT_URL, status=404)
    entry = _old_entry(hass, "SWK08")
    await _set_up(hass, entry)

    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.rumah_zon", "option": option}, blocking=True
    )

    assert entry.data == {"name": "Rumah", "zone": option}
    assert _issue(hass, entry) is None


async def test_repairs_flow_saves_the_answer(hass, aioclient_mock) -> None:
    """The notice asks for the zone, saves it, and reloads the entry with it."""
    aioclient_mock.get(DETECT_URL, status=404)
    assert await async_setup_component(hass, "repairs", {})
    entry = _old_entry(hass, "SWK08")
    await _set_up(hass, entry)
    manager = hass.data["repairs"]["flow_manager"]

    form = await manager.async_init(
        DOMAIN, data={"issue_id": f"zone_renumbered_{entry.entry_id}"}
    )
    assert form["step_id"] == "init"
    done = await manager.async_configure(form["flow_id"], {"zone": "SWK12"})
    await hass.async_block_till_done()

    assert done["type"] == "create_entry"
    assert entry.data == {"name": "Rumah", "zone": "SWK12"}
    assert _shown_zone(hass) == "SWK12"
    assert _issue(hass, entry) is None


async def test_saved_year_of_a_renumbered_zone_is_removed(
    hass, aioclient_mock, hass_storage
) -> None:
    """The saved year can hold the old district's times."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SGR03"})
    entry = _old_entry(hass, "SGR03")
    key = f"{DOMAIN}.{entry.entry_id}"
    hass_storage[key] = {
        "version": 1, "key": key, "data": {"years": {"SGR03-2026": {"prayerTime": [{}]}}}
    }

    await _set_up(hass, entry)

    assert entry.runtime_data.saved_year_keys() == []


async def test_other_states_are_left_alone(hass, aioclient_mock) -> None:
    """A zone that JAKIM did not renumber sends nothing and shows no notice."""
    entry = _old_entry(hass, "WLY01")

    await _set_up(hass, entry)

    assert entry.data == {"name": "Rumah", "zone": "WLY01"}
    assert entry.minor_version == 2
    assert _detects(aioclient_mock) == 0
    assert _issue(hass, entry) is None


def test_zone_list_is_complete() -> None:
    """JAKIM has 69 zones, and every old code leads to real ones."""
    assert len(ZONES) == 69
    assert set().union(*RENUMBERED_ZONES.values()) <= set(ZONES)
    assert set(RENUMBERED_ZONES) == {f"SGR0{n}" for n in range(1, 4)} | {
        f"SWK0{n}" for n in range(1, 10)
    }


def test_notice_has_the_same_text_keys_in_every_language() -> None:
    """A missing key shows the raw key to the user."""
    root = FIXTURES.parent.parent / "custom_components" / "solat_my"

    def keys(name: str) -> set[str]:
        flow = json.loads((root / name).read_text())["issues"]["zone_renumbered"]
        return {json.dumps(sorted(flow)), json.dumps(sorted(flow["fix_flow"]["step"]["init"]))}

    assert keys("strings.json") == keys("translations/ms.json") == keys("translations/en.json")
