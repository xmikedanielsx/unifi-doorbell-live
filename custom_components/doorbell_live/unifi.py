"""UniFi Protect talkback helpers.

Simple mode reuses the Home Assistant UniFi Protect integration's API client.
Standalone mode keeps the explicit console URL / API key path.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

_LOGGER = logging.getLogger(__name__)

UFP_DOMAIN = "unifiprotect"


class UniFiTalkbackError(Exception):
    """Raised when a UniFi talkback session cannot be created."""


@dataclass(slots=True)
class TalkbackSessionInfo:
    """Talkback details returned by UniFi Protect."""

    rtp_url: str
    sampling_rate: int


def _hex_key(value: Any) -> str:
    return "".join(
        char for char in str(value or "").lower() if char in "0123456789abcdef"
    )


def _text_key(value: Any) -> str:
    text = str(value or "").lower()
    return " ".join(
        "".join(char if char.isalnum() else " " for char in text).split()
    )


def _registry_entry(hass: HomeAssistant, entity_id: str) -> Any | None:
    if not entity_id:
        return None
    try:
        return er.async_get(hass).async_get(entity_id)
    except Exception:  # pragma: no cover - defensive against registry races
        return None


def _entry_by_id(hass: HomeAssistant, entry_id: str | None) -> ConfigEntry | None:
    if not entry_id:
        return None
    try:
        entry = hass.config_entries.async_get_entry(entry_id)
    except Exception:  # pragma: no cover - defensive against registry races
        return None
    if entry and entry.domain == UFP_DOMAIN:
        return entry
    return None


def _select_unifi_entry(
    hass: HomeAssistant, registry_entry: Any | None
) -> ConfigEntry:
    candidates: list[ConfigEntry] = []

    if registry_entry is not None:
        entry = _entry_by_id(hass, getattr(registry_entry, "config_entry_id", None))
        if entry:
            candidates.append(entry)

        device_id = getattr(registry_entry, "device_id", None)
        if device_id:
            try:
                device = dr.async_get(hass).async_get(device_id)
            except Exception:  # pragma: no cover - defensive against registry races
                device = None
            if device is not None:
                for candidate_id in getattr(device, "config_entries", ()) or ():
                    entry = _entry_by_id(hass, candidate_id)
                    if entry:
                        candidates.append(entry)

    for entry in hass.config_entries.async_entries(UFP_DOMAIN):
        candidates.append(entry)

    seen: set[str] = set()
    for entry in candidates:
        if entry.entry_id in seen:
            continue
        seen.add(entry.entry_id)
        if (
            entry.state is ConfigEntryState.LOADED
            and getattr(entry, "runtime_data", None) is not None
        ):
            return entry

    raise UniFiTalkbackError(
        "The Home Assistant UniFi Protect integration is not loaded. "
        "Set it up in Settings -> Devices & services and use simple mode."
    )


def _api_for_entry(entry: ConfigEntry) -> tuple[Any, Any]:
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:
        raise UniFiTalkbackError("UniFi Protect integration has no runtime data")
    api = getattr(runtime, "api", runtime)
    if not callable(getattr(api, "create_talkback_session_public", None)):
        raise UniFiTalkbackError(
            "This Home Assistant version does not expose UniFi talkback sessions"
        )
    return runtime, api


def _iter_cameras(runtime: Any, api: Any) -> Any:
    cameras: list[Any] = []

    getter = getattr(runtime, "get_public_cameras", None)
    if callable(getter):
        try:
            for public, private in getter():
                camera = private or public
                if camera is not None:
                    cameras.append(camera)
        except Exception:  # pragma: no cover - bootstrap may still be priming
            pass

    for attribute in ("public_bootstrap", "bootstrap"):
        try:
            bootstrap = getattr(api, attribute, None)
            mapping = getattr(bootstrap, "cameras", None) if bootstrap else None
        except Exception:  # pragma: no cover - private bootstrap may be unavailable
            continue
        if isinstance(mapping, dict):
            cameras.extend(mapping.values())

    seen: set[str] = set()
    for camera in cameras:
        camera_id = str(getattr(camera, "id", "") or "")
        key = camera_id or str(id(camera))
        if key in seen:
            continue
        seen.add(key)
        yield camera


def _camera_identity_tokens(
    registry_entry: Any | None, camera_entity: str
) -> tuple[list[str], list[str]]:
    hex_tokens: list[str] = []
    text_tokens: list[str] = []

    if registry_entry is not None:
        unique_id = str(getattr(registry_entry, "unique_id", "") or "")
        if unique_id:
            hex_tokens.append(unique_id)
            if "_" in unique_id:
                hex_tokens.append(unique_id.split("_", 1)[0])
            text_tokens.append(unique_id)

        original_name = str(getattr(registry_entry, "original_name", "") or "")
        if original_name:
            text_tokens.append(original_name)

        entity_id = str(getattr(registry_entry, "entity_id", "") or "")
        if entity_id:
            text_tokens.append(entity_id)

    if camera_entity:
        text_tokens.append(camera_entity)

    return hex_tokens, text_tokens


def _resolve_camera_id(
    runtime: Any,
    api: Any,
    registry_entry: Any | None,
    camera_entity: str,
    explicit_camera_id: str,
) -> str:
    explicit_camera_id = str(explicit_camera_id or "").strip()
    if explicit_camera_id:
        return explicit_camera_id

    cameras = list(_iter_cameras(runtime, api))
    if not cameras:
        raise UniFiTalkbackError(
            "No cameras were discovered from the UniFi Protect integration. "
            "Set unifi_camera_id explicitly."
        )

    hex_tokens, text_tokens = _camera_identity_tokens(registry_entry, camera_entity)

    for camera in cameras:
        camera_id = str(getattr(camera, "id", "") or "").strip()
        if not camera_id:
            continue
        identities_hex = {
            _hex_key(camera_id),
            _hex_key(getattr(camera, "mac", "")),
        }
        identities_text = {
            _text_key(getattr(camera, "name", "")),
            _text_key(getattr(camera, "display_name", "")),
        }
        identities_text.discard("")

        for token in hex_tokens:
            key = _hex_key(token)
            if len(key) >= 6 and key in identities_hex:
                return camera_id

        for token in text_tokens:
            key = _text_key(token)
            if len(key) < 3:
                continue
            for identity in identities_text:
                if key == identity or key in identity or identity in key:
                    return camera_id

    if len(cameras) == 1:
        only_id = str(getattr(cameras[0], "id", "") or "").strip()
        if only_id:
            return only_id

    raise UniFiTalkbackError(
        "Could not match the camera to UniFi Protect. Set unifi_camera_id explicitly."
    )


def _camera_is_doorbell(camera: Any) -> bool:
    """Best-effort detection of a UniFi Protect doorbell camera."""
    camera_type = str(getattr(camera, "type", "") or "").lower()
    if "doorbell" in camera_type:
        return True
    for attribute in ("is_doorbell", "has_doorbell", "is_doorbell_camera"):
        if bool(getattr(camera, attribute, False)):
            return True
    names = " ".join(
        str(getattr(camera, attr, "") or "")
        for attr in ("name", "display_name")
    ).lower()
    return "doorbell" in names


def _entity_matches_camera(registry_entry: Any, camera: Any) -> bool:
    """Match an entity registry entry to a UniFi Protect camera object."""
    hex_tokens, text_tokens = _camera_identity_tokens(registry_entry, registry_entry.entity_id)
    identities_hex = {
        _hex_key(getattr(camera, "id", "")),
        _hex_key(getattr(camera, "mac", "")),
    }
    identities_hex.discard("")
    identities_text = {
        _text_key(getattr(camera, "name", "")),
        _text_key(getattr(camera, "display_name", "")),
    }
    identities_text.discard("")

    for token in hex_tokens:
        key = _hex_key(token)
        if len(key) >= 6 and key in identities_hex:
            return True
    for token in text_tokens:
        key = _text_key(token)
        if len(key) < 3:
            continue
        if any(key == identity or key in identity or identity in key for identity in identities_text):
            return True
    return False


async def async_discover_unifi_doorbells(hass: HomeAssistant) -> list[dict[str, str]]:
    """Find doorbell camera entities exposed by the HA UniFi Protect integration."""
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)
    discovered: list[dict[str, str]] = []
    seen: set[str] = set()

    for ufp_entry in hass.config_entries.async_entries(UFP_DOMAIN):
        if ufp_entry.state is not ConfigEntryState.LOADED:
            continue
        runtime = getattr(ufp_entry, "runtime_data", None)
        api = getattr(runtime, "api", runtime) if runtime is not None else None
        cameras = list(_iter_cameras(runtime, api)) if runtime is not None else []

        for registry_entry in er.async_entries_for_config_entry(
            entity_registry, ufp_entry.entry_id
        ):
            if registry_entry.domain != "camera":
                continue

            device = None
            if registry_entry.device_id:
                device = device_registry.async_get(registry_entry.device_id)
            device_model = str(getattr(device, "model", "") or "")
            device_name = str(getattr(device, "name", "") or "")
            original_name = str(getattr(registry_entry, "original_name", "") or "")

            matched_camera = next(
                (
                    camera
                    for camera in cameras
                    if _entity_matches_camera(registry_entry, camera)
                ),
                None,
            )
            name_blob = " ".join(
                (device_model, device_name, original_name, registry_entry.entity_id)
            ).lower()
            is_doorbell = "doorbell" in name_blob or (
                matched_camera is not None and _camera_is_doorbell(matched_camera)
            )
            if not is_doorbell:
                continue

            entity_id = str(registry_entry.entity_id or "")
            if not entity_id or entity_id in seen:
                continue
            seen.add(entity_id)
            discovered.append(
                {
                    "entity_id": entity_id,
                    "name": original_name or device_name or entity_id,
                    "camera_id": str(getattr(matched_camera, "id", "") or "")
                    if matched_camera is not None
                    else "",
                }
            )

    return sorted(discovered, key=lambda item: item["name"].lower())


def _session_info(session: Any) -> TalkbackSessionInfo:
    rtp_url = getattr(session, "url", None)
    if not isinstance(rtp_url, str) or not rtp_url.startswith("rtp://"):
        raise UniFiTalkbackError("UniFi did not return a usable rtp:// talkback target")

    sampling_rate = getattr(session, "sampling_rate", 24000)
    try:
        rate = int(sampling_rate)
    except (TypeError, ValueError):
        rate = 24000
    return TalkbackSessionInfo(rtp_url=rtp_url, sampling_rate=rate)


async def async_create_talkback_session_from_integration(
    hass: HomeAssistant,
    *,
    camera_entity: str = "",
    camera_id: str = "",
) -> TalkbackSessionInfo:
    """Create a talkback session with the HA UniFi Protect integration client."""
    registry_entry = _registry_entry(hass, camera_entity)
    entry = _select_unifi_entry(hass, registry_entry)
    runtime, api = _api_for_entry(entry)
    resolved_camera_id = _resolve_camera_id(
        runtime,
        api,
        registry_entry,
        camera_entity,
        camera_id,
    )

    try:
        session = await api.create_talkback_session_public(resolved_camera_id)
    except Exception as err:
        raise UniFiTalkbackError(
            "UniFi Protect integration talkback session failed: "
            f"{type(err).__name__}: {err}"
        ) from err

    _LOGGER.debug(
        "Created UniFi talkback session through integration entry %s",
        entry.entry_id,
    )
    return _session_info(session)


async def async_create_talkback_session(
    hass: HomeAssistant,
    *,
    console_url: str,
    camera_id: str,
    api_key: str,
    verify_ssl: bool,
) -> TalkbackSessionInfo:
    """Open a UniFi Protect talkback session using explicit standalone settings."""
    if not console_url:
        raise UniFiTalkbackError("UniFi console URL is not configured")
    if not camera_id:
        raise UniFiTalkbackError("UniFi camera id is not configured")
    if not api_key:
        raise UniFiTalkbackError("UniFi API key is not configured")

    url = (
        f"{console_url.rstrip('/')}"
        f"/proxy/protect/integration/v1/cameras/{camera_id}/talkback-session"
    )
    session = async_get_clientsession(hass, verify_ssl=verify_ssl)

    try:
        async with session.post(
            url,
            json={},
            headers={"X-API-KEY": api_key, "Accept": "application/json"},
            timeout=ClientTimeout(total=15),
        ) as response:
            if response.status < 200 or response.status >= 300:
                body = await response.text()
                raise UniFiTalkbackError(
                    f"UniFi talkback session failed with HTTP {response.status}: {body[:200]}"
                )
            payload = await response.json(content_type=None)
    except (ClientError, TimeoutError, OSError) as err:
        raise UniFiTalkbackError(f"UniFi talkback session request failed: {err}") from err

    rtp_url = payload.get("url") if isinstance(payload, dict) else None
    sampling_rate = payload.get("samplingRate", 24000) if isinstance(payload, dict) else 24000
    if not isinstance(rtp_url, str) or not rtp_url.startswith("rtp://"):
        raise UniFiTalkbackError("UniFi did not return a usable rtp:// talkback target")

    try:
        rate = int(sampling_rate)
    except (TypeError, ValueError):
        rate = 24000

    _LOGGER.debug("Created UniFi talkback session at rate %s", rate)
    return TalkbackSessionInfo(rtp_url=rtp_url, sampling_rate=rate)
