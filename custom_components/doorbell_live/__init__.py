"""The Doorbell Live integration."""

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv

from . import websocket_api as doorbell_ws
from .const import (
    DATA_MANAGER,
    DOMAIN,
    EVENT_UNIFI_DOORBELL,
    SERVICE_UNIFI_DOORBELL,
)
from .manager import DoorbellLiveManager
from .yaml_config import load_standalone_config

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["switch"]

# Allow a minimal `doorbell_live:` marker in configuration.yaml. Home
# Assistant only calls async_setup() for a custom integration when the domain
# appears in YAML or a config entry already exists. The marker lets a fresh
# install import /config/doorbell_live.yaml into a config entry on startup.
CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: vol.Schema({}, extra=vol.ALLOW_EXTRA)},
    extra=vol.ALLOW_EXTRA,
)

SERVICE_UNIFI_DOORBELL_SCHEMA = vol.Schema(
    {
        vol.Optional("targets"): vol.Any(cv.string, [cv.string]),
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
        vol.Optional("source", default="unifi_protect_doorbell"): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration and register shared APIs."""
    hass.data.setdefault(DOMAIN, {})

    doorbell_ws.async_register(hass)

    async def async_handle_unifi_doorbell(call: ServiceCall) -> None:
        targets = call.data.get("targets")
        if isinstance(targets, str):
            targets = [item.strip() for item in targets.split(",") if item.strip()]
        source = str(call.data.get("source", "automation"))
        entry_id = str(call.data.get("entry_id") or "").strip()
        camera_entity = str(call.data.get("camera_entity") or "").strip()

        managers = [
            data[DATA_MANAGER]
            for data in hass.data.get(DOMAIN, {}).values()
            if isinstance(data, dict) and DATA_MANAGER in data
        ]
        if entry_id:
            managers = [m for m in managers if m.entry.entry_id == entry_id]
        elif camera_entity:
            managers = [m for m in managers if m.camera_entity == camera_entity]
        if not managers:
            hass.bus.async_fire(
                EVENT_UNIFI_DOORBELL,
                {
                    "targets": targets or [],
                    "source": source,
                    "warning": "no_config_entry",
                },
            )
            return

        for manager in managers:
            await manager.async_fire_unifi_doorbell(targets=targets, source=source)

    if not hass.services.has_service(DOMAIN, SERVICE_UNIFI_DOORBELL):
        hass.services.async_register(
            DOMAIN,
            SERVICE_UNIFI_DOORBELL,
            async_handle_unifi_doorbell,
            schema=SERVICE_UNIFI_DOORBELL_SCHEMA,
        )

    async def async_handle_list_clients(call: ServiceCall) -> dict:
        managers = [
            data[DATA_MANAGER]
            for data in hass.data.get(DOMAIN, {}).values()
            if isinstance(data, dict) and DATA_MANAGER in data
        ]
        return {"clients": [client for manager in managers for client in manager.list_clients()]}

    if not hass.services.has_service(DOMAIN, "list_clients"):
        hass.services.async_register(
            DOMAIN,
            "list_clients",
            async_handle_list_clients,
            supports_response=SupportsResponse.ONLY,
        )

    async def async_handle_list_doorbells(call: ServiceCall) -> dict:
        return {
            "doorbells": [
                data[DATA_MANAGER].public_config()
                for data in hass.data.get(DOMAIN, {}).values()
                if isinstance(data, dict) and DATA_MANAGER in data
            ]
        }

    if not hass.services.has_service(DOMAIN, "list_doorbells"):
        hass.services.async_register(
            DOMAIN,
            "list_doorbells",
            async_handle_list_doorbells,
            supports_response=SupportsResponse.ONLY,
        )

    # Reading secrets.yaml/doorbell_live.yaml does blocking disk I/O.
    yaml_config = await hass.async_add_executor_job(load_standalone_config, hass)
    if yaml_config:
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": "import"},
                data=yaml_config,
            )
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Doorbell Live from a config entry."""
    manager = DoorbellLiveManager(hass, entry)
    await manager.async_load()
    hass.data[DOMAIN][entry.entry_id] = {DATA_MANAGER: manager}

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    _LOGGER.debug("Doorbell Live setup complete for %s", entry.title)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False
    data = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if isinstance(data, dict) and DATA_MANAGER in data:
        await data[DATA_MANAGER].async_unload()
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
