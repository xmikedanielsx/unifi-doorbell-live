"""Authenticated WebSocket API for the Doorbell Live card."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import (
    DATA_MANAGER,
    DOMAIN,
    WS_CONFIG,
    WS_LIST_CLIENTS,
    WS_REGISTER_CLIENT,
    WS_TALK_CHUNK,
    WS_TALK_START,
    WS_TALK_STOP,
)
from .manager import DoorbellLiveError, DoorbellLiveManager


def _manager_for(hass: HomeAssistant, message: dict) -> DoorbellLiveManager:
    entry_id = str(message.get("entry_id") or "").strip()
    camera_entity = str(message.get("camera_entity") or "").strip()
    entries = hass.data.get(DOMAIN, {})
    if entry_id and entry_id in entries and DATA_MANAGER in entries[entry_id]:
        return entries[entry_id][DATA_MANAGER]
    for data in entries.values():
        if not isinstance(data, dict) or DATA_MANAGER not in data:
            continue
        manager = data[DATA_MANAGER]
        if camera_entity and manager.camera_entity == camera_entity:
            return manager
    for data in entries.values():
        if isinstance(data, dict) and DATA_MANAGER in data:
            return data[DATA_MANAGER]
    raise DoorbellLiveError("Doorbell Live is not configured")


def _client_id(connection, message: dict) -> str:
    return str(message.get("client_id") or getattr(connection, "user_id", "") or "unknown")


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_CONFIG,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_config(hass: HomeAssistant, connection, message: dict) -> None:
    manager = _manager_for(hass, message)
    connection.send_result(message["id"], manager.public_config())


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_REGISTER_CLIENT,
        vol.Required("client_id"): cv.string,
        vol.Optional("name", default=""): cv.string,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_register_client(hass: HomeAssistant, connection, message: dict) -> None:
    manager = _manager_for(hass, message)
    user_id = getattr(getattr(connection, "user", None), "id", None)
    client = manager.register_client(message["client_id"], message["name"], user_id)
    connection.send_result(message["id"], {"ok": True, "client": client})


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_LIST_CLIENTS,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_list_clients(hass: HomeAssistant, connection, message: dict) -> None:
    if not connection.user.is_admin:
        connection.send_error(message["id"], "unauthorized", "Admin required")
        return
    manager = _manager_for(hass, message)
    connection.send_result(message["id"], {"clients": manager.list_clients()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TALK_START,
        vol.Optional("client_id", default=""): cv.string,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_talk_start(hass: HomeAssistant, connection, message: dict) -> None:
    if not connection.user.is_admin:
        connection.send_error(message["id"], "unauthorized", "Talkback requires an admin user")
        return
    manager = _manager_for(hass, message)
    client_id = _client_id(connection, message)
    try:
        result = await manager.async_start_talkback(client_id)
        manager.bind_session(result["session_id"], client_id)
    except DoorbellLiveError as err:
        connection.send_error(message["id"], "talkback_error", str(err))
        return
    connection.send_result(message["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TALK_CHUNK,
        vol.Required("session_id"): cv.string,
        vol.Required("chunk"): cv.string,
        vol.Optional("client_id", default=""): cv.string,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_talk_chunk(hass: HomeAssistant, connection, message: dict) -> None:
    manager = _manager_for(hass, message)
    client_id = _client_id(connection, message)
    try:
        await manager.async_write_talkback(
            session_id=message["session_id"],
            client_id=client_id,
            chunk=message["chunk"],
        )
    except DoorbellLiveError as err:
        connection.send_error(message["id"], "talkback_error", str(err))
        return
    connection.send_result(message["id"], {"ok": True})


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TALK_STOP,
        vol.Optional("session_id", default=""): cv.string,
        vol.Optional("client_id", default=""): cv.string,
        vol.Optional("entry_id"): cv.string,
        vol.Optional("camera_entity"): cv.string,
    }
)
@websocket_api.async_response
async def ws_talk_stop(hass: HomeAssistant, connection, message: dict) -> None:
    manager = _manager_for(hass, message)
    client_id = _client_id(connection, message)
    session_id = str(message.get("session_id") or "").strip() or None
    await manager.async_stop_talkback(session_id=session_id, client_id=client_id)
    connection.send_result(message["id"], {"ok": True})


def async_register(hass: HomeAssistant) -> None:
    """Register WebSocket commands once."""
    for command in (
        ws_config,
        ws_register_client,
        ws_list_clients,
        ws_talk_start,
        ws_talk_chunk,
        ws_talk_stop,
    ):
        websocket_api.async_register_command(hass, command)
