"""Tests for JAKIM's 2027 renumbering of the Selangor and Sarawak zones."""
from __future__ import annotations

import json
from datetime import timedelta

import pytest
from homeassistant.core import State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMockResponse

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


def _answer_detect(aioclient_mock, **reply) -> None:
    """Replace what the detect request gets."""
    aioclient_mock._mocks = [m for m in aioclient_mock._mocks if "detect" not in str(m._url)]
    aioclient_mock.get(DETECT_URL, **reply)


def _times_fetched(aioclient_mock) -> int:
    return sum(
        "/monthly/" in str(call[1]) or "/yearly/" in str(call[1])
        for call in aioclient_mock.mock_calls
    )


async def _wait(hass, freezer, **time) -> None:
    freezer.tick(timedelta(**time))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _shown_zone(hass) -> str:
    return hass.states.get("select.rumah_zon").state


@pytest.mark.parametrize(
    ("old", "home"),
    [
        ("SGR01", "SGR01"),  # Hulu Selangor, which JAKIM's old SGR01 held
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
    ("old", "new"), [(old, *zones) for old, zones in RENUMBERED_ZONES.items() if len(zones) == 1]
)
async def test_code_with_one_new_zone_moves_without_the_home(
    hass, aioclient_mock, old, new
) -> None:
    """Kuching's SWK08 can only be SWK12, wherever the home is and even offline."""
    aioclient_mock.get(DETECT_URL, exc=TimeoutError())
    entry = _old_entry(hass, old)

    await _set_up(hass, entry)

    assert entry.data == {"name": "Rumah", "zone": new}
    assert hass.states.get("sensor.rumah_subuh").attributes["zone"] == new
    assert _detects(aioclient_mock) == 0
    assert _issue(hass, entry) is None


@pytest.mark.parametrize(
    "reply",
    [
        {"json": {"zone": "SGR08"}},  # the entry follows another place
        {"json": {"zone": "ZZZ99"}},
        {"status": 404},  # home location outside Malaysia
        {"exc": TimeoutError()},
    ],
)
async def test_no_times_until_the_zone_is_settled(hass, aioclient_mock, freezer, reply) -> None:
    """The old code now names another district, so its times never show."""
    aioclient_mock.get(DETECT_URL, **reply)
    entry = _old_entry(hass, "SWK04")

    await _set_up(hass, entry)
    await _wait(hass, freezer, hours=13)

    for sensor in ("subuh", "maghrib", "waktu_solat_seterusnya", "waktu_solat_semasa"):
        assert hass.states.get(f"sensor.rumah_{sensor}").state == "unavailable"
    assert hass.states.get("calendar.rumah_kalendar_solat").state == "unavailable"
    assert await entry.runtime_data.async_get_month(2026, 10) is None
    assert _times_fetched(aioclient_mock) == 0
    assert _shown_zone(hass) == "unknown"
    issue = _issue(hass, entry)
    assert issue.is_fixable
    assert issue.translation_placeholders == {"name": "Rumah", "zone": "SWK04"}
    # Only its own notice. The API works.
    assert len(ir.async_get(hass).issues) == 1


async def test_tries_again_without_a_restart(hass, aioclient_mock, freezer) -> None:
    """A start without a network settles the zone once the network is back."""
    aioclient_mock.get(DETECT_URL, exc=TimeoutError())
    entry = _old_entry(hass, "SWK04")
    await _set_up(hass, entry)
    await _wait(hass, freezer, minutes=16)
    assert _detects(aioclient_mock) == 2
    assert _issue(hass, entry)

    _answer_detect(aioclient_mock, json={"zone": "SWK08"})
    await _wait(hass, freezer, minutes=16)

    assert entry.data == {"name": "Rumah", "zone": "SWK08"}
    assert hass.states.get("sensor.rumah_subuh").attributes["zone"] == "SWK08"
    assert _shown_zone(hass) == "SWK08"
    assert _issue(hass, entry) is None
    asked = _detects(aioclient_mock)
    await _wait(hass, freezer, hours=1)
    assert _detects(aioclient_mock) == asked


async def test_choice_made_during_a_retry_stays(hass, aioclient_mock, freezer) -> None:
    """The home's answer comes after the user chose another zone."""
    aioclient_mock.get(DETECT_URL, status=404)
    entry = _old_entry(hass, "SWK04")
    await _set_up(hass, entry)

    async def choose_first(method, url, data):
        await hass.services.async_call(
            "select", "select_option",
            {"entity_id": "select.rumah_zon", "option": "SWK07"}, blocking=True,
        )
        return AiohttpClientMockResponse(method, url, json={"zone": "SWK08"})

    _answer_detect(aioclient_mock, side_effect=choose_first)
    await _wait(hass, freezer, minutes=16)

    assert entry.data == {"name": "Rumah", "zone": "SWK07"}


@pytest.mark.parametrize(
    ("other", "minor_version"),
    [
        ("SGR01", 1),  # the same old code
        ("SGR03", 1),  # an old code that can also mean Shah Alam
        ("SGR03", 2),  # already there
    ],
)
async def test_asks_when_another_entry_can_be_at_the_home(
    hass, aioclient_mock, other, minor_version
) -> None:
    """One of the two entries follows another place, and nothing says which."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SGR03"})
    entry = _old_entry(hass, "SGR01")
    MockConfigEntry(
        domain=DOMAIN, title="Pejabat", data={"name": "Pejabat", "zone": other},
        minor_version=minor_version,
    ).add_to_hass(hass)

    await _set_up(hass, entry)

    assert entry.data["zone"] == "SGR01"
    assert _issue(hass, entry)
    assert hass.states.get("sensor.rumah_subuh").state == "unavailable"


async def test_moves_when_the_other_entry_is_elsewhere(hass, aioclient_mock) -> None:
    """A second entry in Johor says nothing about this one."""
    aioclient_mock.get(DETECT_URL, json={"zone": "SGR03"})
    entry = _old_entry(hass, "SGR01")
    MockConfigEntry(
        domain=DOMAIN, title="Kampung", data={"name": "Kampung", "zone": "JHR02"}
    ).add_to_hass(hass)

    await _set_up(hass, entry)

    assert entry.data["zone"] == "SGR03"


async def test_entry_left_waiting_by_1_0_18_is_settled(hass, aioclient_mock) -> None:
    """1.0.17 and 1.0.18 marked the entry and went on with the old code."""
    aioclient_mock.get(DETECT_URL, status=404)
    entry = MockConfigEntry(
        domain=DOMAIN, title="Rumah", minor_version=2,
        data={"name": "Rumah", "zone": "SWK08", "zone_unconfirmed": True},
    )
    entry.add_to_hass(hass)

    await _set_up(hass, entry)

    assert entry.data == {"name": "Rumah", "zone": "SWK12"}


@pytest.mark.parametrize("option", ["SWK08", "SWK04"])
async def test_choosing_a_zone_clears_the_notice(hass, aioclient_mock, option) -> None:
    """Any choice in the Zon entity counts, even the old code."""
    aioclient_mock.get(DETECT_URL, status=404)
    entry = _old_entry(hass, "SWK04")
    await _set_up(hass, entry)

    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.rumah_zon", "option": option}, blocking=True
    )

    assert entry.data == {"name": "Rumah", "zone": option}
    assert hass.states.get("sensor.rumah_subuh").attributes["zone"] == option
    assert _issue(hass, entry) is None


async def test_repairs_flow_saves_the_answer(hass, aioclient_mock) -> None:
    """The notice asks for the zone, saves it, and reloads the entry with it."""
    aioclient_mock.get(DETECT_URL, status=404)
    assert await async_setup_component(hass, "repairs", {})
    entry = _old_entry(hass, "SWK04")
    await _set_up(hass, entry)
    manager = hass.data["repairs"]["flow_manager"]

    form = await manager.async_init(
        DOMAIN, data={"issue_id": f"zone_renumbered_{entry.entry_id}"}
    )
    assert form["step_id"] == "init"
    done = await manager.async_configure(form["flow_id"], {"zone": "SWK08"})
    await hass.async_block_till_done()

    assert done["type"] == "create_entry"
    assert entry.data == {"name": "Rumah", "zone": "SWK08"}
    assert _shown_zone(hass) == "SWK08"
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
