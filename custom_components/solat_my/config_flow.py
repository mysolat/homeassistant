"""Config flow for Waktu Solat Malaysia integration."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    API_BASE_URL,
    CONF_NAME,
    CONF_ZONE,
    DEFAULT_NAME,
    DEFAULT_ZONE,
    DOMAIN,
)
from .zones import async_detect_zone, zone_options

_LOGGER = logging.getLogger(__name__)


async def _validate_zone(hass: HomeAssistant, zone: str) -> dict[str, str] | None:
    """Validate zone by calling the API. Returns None on success, error dict on failure."""
    url = f"{API_BASE_URL}/daily/{zone}"
    try:
        session = async_get_clientsession(hass)
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
            if response.status != 200:
                return {"base": "cannot_connect"}
            data = await response.json()
            if data.get("status") != "OK!":
                return {"base": "invalid_zone"}
    except (aiohttp.ClientError, TimeoutError):
        return {"base": "cannot_connect"}
    except Exception:  # pylint: disable=broad-except
        return {"base": "unknown"}
    return None


class SolatMyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Waktu Solat Malaysia."""

    VERSION = 1
    # 2: the zone code is in JAKIM's 2027 meaning. See async_migrate_entry.
    MINOR_VERSION = 2
    _suggested_zone: str | None = None
    _detected: bool = False

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            zone = user_input[CONF_ZONE]

            # Use lowercase name as unique_id to prevent duplicate device names
            await self.async_set_unique_id(name.lower())
            self._abort_if_unique_id_configured()

            error = await _validate_zone(self.hass, zone)
            if error:
                errors.update(error)
            else:
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_NAME: name,
                        CONF_ZONE: zone,
                    },
                )

        if not self._detected:
            self._detected = True
            self._suggested_zone = await async_detect_zone(self.hass)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Required(CONF_ZONE, default=self._suggested_zone or DEFAULT_ZONE): SelectSelector(
                    SelectSelectorConfig(
                        options=zone_options(),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )
