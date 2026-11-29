"""Switch entities for Doorbell Live."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_NOTIFY_ENABLED, DATA_MANAGER, DOMAIN
from .manager import DoorbellLiveManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Doorbell Live switches."""
    manager: DoorbellLiveManager = hass.data[DOMAIN][entry.entry_id][DATA_MANAGER]
    async_add_entities([DoorbellNotificationsSwitch(hass, entry, manager)])


class DoorbellNotificationsSwitch(SwitchEntity):
    """Control the built-in doorbell notification."""

    _attr_has_entity_name = True
    _attr_translation_key = "notifications"
    _attr_icon = "mdi:bell-ring"

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        manager: DoorbellLiveManager,
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._manager = manager
        self._attr_unique_id = f"{entry.entry_id}_notifications"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Doorbell Live",
            model="UniFi Protect Doorbell Live",
        )

    @property
    def is_on(self) -> bool:
        return self._manager.notify_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    async def _async_set_enabled(self, enabled: bool) -> None:
        self._manager.config[CONF_NOTIFY_ENABLED] = enabled
        options = dict(self._entry.options)
        options[CONF_NOTIFY_ENABLED] = enabled
        self._hass.config_entries.async_update_entry(self._entry, options=options)
        self.async_write_ha_state()
