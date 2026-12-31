"""Repairs flow that asks for the zone after JAKIM renumbered them."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import CONF_ZONE
from .zones import async_save_zone, zone_options


class ZoneRenumberedFlow(RepairsFlow):
    """Ask the user to pick the zone, then reload the entry with it."""

    def __init__(self, entry_id: str) -> None:
        """Remember which entry the notice is about."""
        self._entry_id = entry_id

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Show the zone list, and save the answer."""
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None:
            return self.async_abort(reason="entry_removed")

        # Home Assistant opens the first step with {"issue_id": ...}, not None.
        if user_input and CONF_ZONE in user_input:
            async_save_zone(self.hass, entry, user_input[CONF_ZONE])
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_create_entry(data={})

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ZONE): SelectSelector(
                        SelectSelectorConfig(
                            options=zone_options(), mode=SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
            description_placeholders={"name": entry.title, "zone": entry.data[CONF_ZONE]},
        )


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Create the flow for the only fixable notice, zone_renumbered."""
    return ZoneRenumberedFlow(str((data or {}).get("entry_id")))
