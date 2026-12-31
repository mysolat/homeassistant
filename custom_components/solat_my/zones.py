"""Find, save and check the prayer time zone of a config entry."""
from __future__ import annotations

import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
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


async def async_confirm_zone(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Move an old zone code by the home location, or ask the user to pick.

    The code alone cannot say which town the user meant. The home location can,
    but only when it is in a zone that the old code was split into. Any other
    answer means that this entry follows another place.
    """
    old = entry.data[CONF_ZONE]
    detected = await async_detect_zone(hass)
    if detected is not None and detected in RENUMBERED_ZONES.get(old, set()):
        _LOGGER.info("JAKIM renumbered zone %s. %s now uses %s", old, entry.title, detected)
        async_save_zone(hass, entry, detected)
        return

    issue_id = _issue_id(entry)
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        data={"entry_id": entry.entry_id},
        is_fixable=True,
        severity=ir.IssueSeverity.ERROR,
        translation_key="zone_renumbered",
        translation_placeholders={"name": entry.title, "zone": old},
    )
    entry.async_on_unload(lambda: ir.async_delete_issue(hass, DOMAIN, issue_id))
