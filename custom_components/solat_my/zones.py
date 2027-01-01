"""Find, save and check the prayer time zone of a config entry."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.selector import SelectOptionDict

from .const import (
    API_BASE_URL,
    API_DETECT_ENDPOINT,
    CONF_ZONE,
    CONF_ZONE_UNCONFIRMED,
    DOMAIN,
    RENUMBERED_ZONES,
    ZONES,
)

_LOGGER = logging.getLogger(__name__)

# How often an entry with an unsettled zone asks for the home's zone again.
CONFIRM_INTERVAL = timedelta(minutes=15)


def zone_options() -> list[SelectOptionDict]:
    """Return every zone as a dropdown option."""
    return [
        SelectOptionDict(value=code, label=f"{code} — {desc}")
        for code, desc in sorted(ZONES.items())
    ]


async def async_detect_zone(hass: HomeAssistant) -> str | None:
    """Return the zone for Home Assistant's home location, or None if unknown."""
    params = {
        # About 1 km. Zones are much larger, so this keeps the result and
        # avoids sending the exact home position.
        "latitude": f"{hass.config.latitude:.2f}",
        "longitude": f"{hass.config.longitude:.2f}",
    }
    try:
        session = async_get_clientsession(hass)
        async with session.get(
            f"{API_BASE_URL}{API_DETECT_ENDPOINT}",
            params=params,
            timeout=aiohttp.ClientTimeout(total=10),
        ) as response:
            if response.status != 200:
                return None
            data = await response.json()
    except (aiohttp.ClientError, TimeoutError, ValueError):
        return None
    zone = data.get("zone") if isinstance(data, dict) else None
    return zone if zone in ZONES else None


def _issue_id(entry: ConfigEntry) -> str:
    return f"zone_renumbered_{entry.entry_id}"


def async_save_zone(hass: HomeAssistant, entry: ConfigEntry, zone: str) -> None:
    """Save a zone in JAKIM's 2027 meaning and remove the notice that asks for one."""
    data = {**entry.data, CONF_ZONE: zone}
    data.pop(CONF_ZONE_UNCONFIRMED, None)
    hass.config_entries.async_update_entry(entry, data=data)
    ir.async_delete_issue(hass, DOMAIN, _issue_id(entry))


def zone_is_confirmed(entry: ConfigEntry) -> bool:
    """Whether the saved code is in JAKIM's 2027 meaning."""
    return not entry.data.get(CONF_ZONE_UNCONFIRMED)


def _another_entry_can_be_at(hass: HomeAssistant, entry: ConfigEntry, zone: str) -> bool:
    """Whether another entry is in this zone, or has an old code that can mean it."""
    for other in hass.config_entries.async_entries(DOMAIN):
        if other.entry_id == entry.entry_id:
            continue
        saved = other.data.get(CONF_ZONE)
        # An entry that did not start yet can still wait for its migration.
        is_old = other.minor_version < 2 or not zone_is_confirmed(other)
        if zone in (RENUMBERED_ZONES.get(saved, {saved}) if is_old else {saved}):
            return True
    return False


async def _async_new_zone(hass: HomeAssistant, entry: ConfigEntry) -> str | None:
    """Return the 2027 zone for an old code, or None when only the user can tell."""
    zones = RENUMBERED_ZONES.get(entry.data[CONF_ZONE], set())
    if len(zones) == 1:
        return next(iter(zones))
    detected = await async_detect_zone(hass)
    # Outside these zones, the entry follows another place than the home. With a
    # second entry that can be at the home, either one can follow another place.
    if detected not in zones or _another_entry_can_be_at(hass, entry, detected):
        return None
    return detected


async def async_confirm_zone(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Move an old zone code to its 2027 zone. Return whether the zone is settled."""
    zone = await _async_new_zone(hass, entry)
    # The user can choose a zone while the request runs. That choice stays.
    if zone_is_confirmed(entry):
        return True
    if zone is None:
        return False
    _LOGGER.info(
        "JAKIM renumbered zone %s. %s now uses %s", entry.data[CONF_ZONE], entry.title, zone
    )
    async_save_zone(hass, entry, zone)
    return True


def async_ask_for_zone(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Show the notice that asks for the zone, and try again until it is settled."""
    issue_id = _issue_id(entry)
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        data={"entry_id": entry.entry_id},
        is_fixable=True,
        severity=ir.IssueSeverity.ERROR,
        translation_key="zone_renumbered",
        translation_placeholders={"name": entry.title, "zone": entry.data[CONF_ZONE]},
    )
    entry.async_on_unload(lambda: ir.async_delete_issue(hass, DOMAIN, issue_id))

    async def _try_again(_: datetime) -> None:
        if zone_is_confirmed(entry):
            return
        if await async_confirm_zone(hass, entry):
            hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(async_track_time_interval(hass, _try_again, CONFIRM_INTERVAL))
