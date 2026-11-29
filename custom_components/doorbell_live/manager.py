"""Runtime manager for Doorbell Live."""

from __future__ import annotations

import base64
import binascii
from datetime import UTC, datetime
import logging
from pathlib import Path
import secrets
from typing import Any

import yaml
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from .const import (
    AUDIO_URL_PREFIX,
    CONF_ALERT_ENABLED,
    CONF_ALERT_SOUND_URL,
    CONF_ALERT_SPEAKERS,
    CONF_ALERT_VOLUME,
    CONF_AUTO_OPEN_TARGETS,
    CONF_AUTO_OPEN_RETURN_SECONDS,
    CONF_CAMERA_ENTITY,
    CONF_DASHBOARD_PATH,
    CONF_DEFAULT_MUTED,
    CONF_EXTERNAL_BASE_URL,
    CONF_FFMPEG_PATH,
    CONF_MODE,
    CONF_NOTIFY_CHANNEL,
    CONF_NOTIFY_COLOR,
    CONF_NOTIFY_ENABLED,
    CONF_NOTIFY_ICON,
    CONF_NOTIFY_ICON_COLOR,
    CONF_NOTIFY_MESSAGE,
    CONF_NOTIFY_SERVICES,
    CONF_NOTIFY_TAG,
    CONF_NOTIFY_TITLE,
    CONF_TARGET_SOUND_ENABLED,
    CONF_TARGET_SOUND_URL,
    CONF_TARGET_SOUND_VOLUME,
    CONF_TALKBACK_ENABLED,
    CONF_UNIFI_API_KEY,
    CONF_UNIFI_API_KEY_SECRET,
    CONF_UNIFI_CAMERA_ID,
    CONF_UNIFI_CONSOLE_URL,
    CONF_UNIFI_MODE,
    CONF_VERIFY_SSL,
    DATA_CLIENTS,
    DEFAULT_AUTO_OPEN_RETURN_SECONDS,
    DEFAULT_DASHBOARD_PATH,
    DEFAULT_MUTED,
    DEFAULT_MODE,
    DEFAULT_NOTIFY_CHANNEL,
    DEFAULT_NOTIFY_COLOR,
    DEFAULT_NOTIFY_ENABLED,
    DEFAULT_NOTIFY_ICON,
    DEFAULT_NOTIFY_ICON_COLOR,
    DEFAULT_NOTIFY_MESSAGE,
    DEFAULT_NOTIFY_TAG,
    DEFAULT_NOTIFY_TITLE,
    DEFAULT_ALERT_ENABLED,
    DEFAULT_ALERT_VOLUME,
    DEFAULT_TARGET_SOUND_ENABLED,
    DEFAULT_TARGET_SOUND_VOLUME,
    DEFAULT_TALKBACK_ENABLED,
    DEFAULT_VERIFY_SSL,
    EVENT_UNIFI_DOORBELL,
    EVENT_TALK_STATE,
    SECRET_PREFIX,
    UNIFI_MODE_SIMPLE,
    UNIFI_MODE_STANDALONE,
    normalize_auto_open_return_seconds,
    normalize_entity_ids,
    normalize_notify_services,
)
from .talkback import TalkbackSession
from .unifi import (
    UniFiTalkbackError,
    async_create_talkback_session,
    async_create_talkback_session_from_integration,
)
from .unifi_mode import normalize_unifi_mode

_LOGGER = logging.getLogger(__name__)


class DoorbellLiveError(Exception):
    """Base class for manager errors."""


def _read_secret_file(hass: HomeAssistant, name: str) -> str | None:
    path = Path(hass.config.path("secrets.yaml"))
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return None
    if isinstance(data, dict):
        value = data.get(name)
        return str(value) if value is not None else None
    return None


class DoorbellLiveManager:
    """Holds config, client registry, and active talkback sessions."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.config: dict[str, Any] = {**entry.data, **entry.options}
        self.clients: dict[str, dict[str, Any]] = {}
        self.talkbacks: dict[str, TalkbackSession] = {}
        self._store = Store(hass, 1, f"doorbell_live.clients.{entry.entry_id}")

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self.clients = {
                str(key): dict(value) for key, value in stored.items() if isinstance(value, dict)
            }

    async def async_unload(self) -> None:
        for session_id in list(self.talkbacks):
            await self.async_stop_talkback(session_id=session_id)

    @property
    def camera_entity(self) -> str:
        return str(self.config.get(CONF_CAMERA_ENTITY) or "")

    @property
    def dashboard_path(self) -> str:
        return str(self.config.get(CONF_DASHBOARD_PATH) or DEFAULT_DASHBOARD_PATH)

    @property
    def external_base_url(self) -> str:
        return str(self.config.get(CONF_EXTERNAL_BASE_URL) or "").rstrip("/")

    @property
    def mode(self) -> str:
        return str(self.config.get(CONF_MODE) or DEFAULT_MODE)

    @property
    def unifi_mode(self) -> str:
        return normalize_unifi_mode(self.config.get(CONF_UNIFI_MODE), self.config)

    @property
    def auto_open_targets(self) -> list[str]:
        value = self.config.get(CONF_AUTO_OPEN_TARGETS) or []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        return []

    @property
    def auto_open_return_seconds(self) -> int:
        return normalize_auto_open_return_seconds(
            self.config.get(
                CONF_AUTO_OPEN_RETURN_SECONDS, DEFAULT_AUTO_OPEN_RETURN_SECONDS
            )
        )

    @property
    def talkback_enabled(self) -> bool:
        return bool(self.config.get(CONF_TALKBACK_ENABLED, DEFAULT_TALKBACK_ENABLED))

    @property
    def notify_enabled(self) -> bool:
        return bool(self.config.get(CONF_NOTIFY_ENABLED, DEFAULT_NOTIFY_ENABLED))

    @property
    def notify_services(self) -> list[str]:
        return normalize_notify_services(self.config.get(CONF_NOTIFY_SERVICES, []))

    @property
    def notify_title(self) -> str:
        return str(self.config.get(CONF_NOTIFY_TITLE) or DEFAULT_NOTIFY_TITLE)

    @property
    def notify_message(self) -> str:
        return str(self.config.get(CONF_NOTIFY_MESSAGE) or DEFAULT_NOTIFY_MESSAGE)

    @property
    def notify_icon(self) -> str:
        return str(self.config.get(CONF_NOTIFY_ICON) or DEFAULT_NOTIFY_ICON)

    @property
    def notify_tag(self) -> str:
        return str(self.config.get(CONF_NOTIFY_TAG) or DEFAULT_NOTIFY_TAG)

    @property
    def notify_channel(self) -> str:
        return str(self.config.get(CONF_NOTIFY_CHANNEL) or DEFAULT_NOTIFY_CHANNEL)

    @property
    def notify_icon_color(self) -> str:
        return str(
            self.config.get(CONF_NOTIFY_ICON_COLOR) or DEFAULT_NOTIFY_ICON_COLOR
        )

    @property
    def notify_color(self) -> str:
        return str(self.config.get(CONF_NOTIFY_COLOR) or DEFAULT_NOTIFY_COLOR)

    @property
    def target_sound_enabled(self) -> bool:
        return bool(
            self.config.get(CONF_TARGET_SOUND_ENABLED, DEFAULT_TARGET_SOUND_ENABLED)
        )

    @property
    def target_sound_url(self) -> str:
        return str(self.config.get(CONF_TARGET_SOUND_URL) or "")

    @property
    def target_sound_volume(self) -> float:
        try:
            value = float(
                self.config.get(
                    CONF_TARGET_SOUND_VOLUME, DEFAULT_TARGET_SOUND_VOLUME
                )
            )
        except (TypeError, ValueError):
            return DEFAULT_TARGET_SOUND_VOLUME
        return min(1.0, max(0.0, value))

    @property
    def alert_enabled(self) -> bool:
        return bool(self.config.get(CONF_ALERT_ENABLED, DEFAULT_ALERT_ENABLED))

    @property
    def alert_speakers(self) -> list[str]:
        return normalize_entity_ids(self.config.get(CONF_ALERT_SPEAKERS, []))

    @property
    def alert_sound_url(self) -> str:
        return str(self.config.get(CONF_ALERT_SOUND_URL) or "")

    @property
    def alert_volume(self) -> float:
        try:
            value = float(self.config.get(CONF_ALERT_VOLUME, DEFAULT_ALERT_VOLUME))
        except (TypeError, ValueError):
            return DEFAULT_ALERT_VOLUME
        return min(1.0, max(0.0, value))

    def _absolute_media_url(self, url: str) -> str:
        """Make a stored /local/ URL usable by external media players."""
        value = str(url or "").strip()
        if not value:
            return ""
        if value.startswith(("http://", "https://")):
            return value
        if value.startswith(AUDIO_URL_PREFIX) and self.external_base_url:
            return f"{self.external_base_url}{value}"
        return value

    def public_config(self) -> dict[str, Any]:
        """Return non-sensitive config safe to send to the browser card."""
        return {
            "entry_id": self.entry.entry_id,
            "name": self.config.get("name", "Doorbell Live"),
            "mode": self.mode,
            "unifi_mode": self.unifi_mode,
            "camera_entity": self.camera_entity,
            "dashboard_path": self.dashboard_path,
            "external_base_url": self.external_base_url,
            "talkback_enabled": self.talkback_enabled,
            "auto_open_targets": self.auto_open_targets,
            "auto_open_return_seconds": self.auto_open_return_seconds,
            "default_muted": bool(self.config.get(CONF_DEFAULT_MUTED, DEFAULT_MUTED)),
        }

    def register_client(self, client_id: str, name: str, user_id: str | None) -> dict[str, Any]:
        """Register or refresh a browser client."""
        client_id = str(client_id).strip()
        if not client_id:
            raise DoorbellLiveError("client_id is required")
        client = {
            "client_id": client_id,
            "name": str(name or client_id).strip(),
            "user_id": user_id,
            "last_seen": datetime.now(UTC).isoformat(),
        }
        self.clients[client_id] = client
        self._store.async_delay_save(lambda: self.clients, 30)
        return client

    def list_clients(self) -> list[dict[str, Any]]:
        return sorted(self.clients.values(), key=lambda item: str(item.get("name", "")))

    def _notification_url(self) -> str:
        path = self.dashboard_path
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{path}?doorbell=1"

    def _notification_payload(self) -> dict[str, Any]:
        """Build a generic HA notify payload with Companion App extras."""
        url = self._notification_url()
        data: dict[str, Any] = {
            "url": url,
            "clickAction": url,
            "actions": [{"action": "URI", "title": "Open Doorbell", "uri": url}],
            "notification_icon": self.notify_icon,
            "tag": self.notify_tag,
        }
        if self.notify_channel:
            data["channel"] = self.notify_channel
        if self.notify_icon_color:
            data["notification_icon_color"] = self.notify_icon_color
        if self.notify_color:
            data["color"] = self.notify_color
        return {
            "title": self.notify_title,
            "message": self.notify_message,
            "data": data,
        }

    async def async_send_notification(self) -> None:
        """Send the built-in notification through user-selected HA notify services."""
        if not self.notify_enabled:
            return
        services = self.notify_services
        if not services:
            _LOGGER.debug(
                "Doorbell notification is enabled but no notify service is configured"
            )
            return

        payload = self._notification_payload()
        for service in services:
            domain, _, name = service.partition(".")
            if not self.hass.services.has_service(domain, name):
                _LOGGER.warning(
                    "Notify service %s is not available; check Doorbell Live notification options",
                    service,
                )
                continue
            try:
                await self.hass.services.async_call(
                    domain, name, payload, blocking=True
                )
            except Exception as err:  # pragma: no cover - depends on notify platform
                _LOGGER.warning(
                    "Failed to send doorbell notification via %s: %s", service, err
                )

    async def async_send_speaker_alert(self) -> None:
        """Play the configured alert MP3 on selected HA media_player entities."""
        if not self.alert_enabled:
            return
        speakers = self.alert_speakers
        if not speakers:
            _LOGGER.debug(
                "Speaker alert is enabled but no media_player is configured"
            )
            return
        url = self._absolute_media_url(self.alert_sound_url)
        if not url:
            _LOGGER.debug("Speaker alert is enabled but no MP3 is configured")
            return

        # Music Assistant has a real announcement service: it pauses the
        # current track, plays the sound at the requested volume, then restores
        # both the track position and the original volume. Using plain
        # media_player.play_media there would replace the queue and skip ahead.
        announce_volume = max(1, min(100, round(self.alert_volume * 100)))
        ma_announcements = self.hass.services.has_service(
            "music_assistant", "play_announcement"
        )
        registry = er.async_get(self.hass) if ma_announcements else None

        for entity_id in speakers:
            if self.hass.states.get(entity_id) is None:
                _LOGGER.warning(
                    "Speaker alert target %s is not available", entity_id
                )
                continue

            registry_entry = registry.async_get(entity_id) if registry else None
            if registry_entry and registry_entry.platform == "music_assistant":
                try:
                    await self.hass.services.async_call(
                        "music_assistant",
                        "play_announcement",
                        {
                            "entity_id": entity_id,
                            "url": url,
                            "announce_volume": announce_volume,
                        },
                        blocking=False,
                    )
                except Exception as err:  # pragma: no cover - player dependent
                    _LOGGER.warning(
                        "Failed to play doorbell announcement on %s: %s",
                        entity_id,
                        err,
                    )
                continue

            try:
                await self.hass.services.async_call(
                    "media_player",
                    "volume_set",
                    {"entity_id": entity_id, "volume_level": self.alert_volume},
                    blocking=False,
                )
            except Exception as err:  # pragma: no cover - player dependent
                _LOGGER.debug(
                    "Could not set volume on %s: %s", entity_id, err
                )
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": entity_id,
                        "media_content_id": url,
                        "media_content_type": "music",
                        "announce": True,
                    },
                    blocking=False,
                )
            except Exception as err:  # pragma: no cover - player dependent
                _LOGGER.warning(
                    "Failed to play doorbell alert on %s: %s", entity_id, err
                )

    async def async_fire_unifi_doorbell(
        self,
        *,
        targets: list[str] | None = None,
        source: str = "unifi_protect_doorbell",
    ) -> dict[str, Any]:
        """Fire the doorbell event and send the configured notification.

        ``targets`` only controls auto-open. Notifications use the notify services
        configured in the integration options.
        """
        event_targets = self.auto_open_targets if targets is None else targets
        target_sound_url = ""
        target_sound_volume = 0.0
        if self.target_sound_enabled and self.target_sound_url:
            # Keep this relative for the browser card. The card runs inside HA,
            # so /local/... works on both internal and external hostnames.
            target_sound_url = self.target_sound_url
            target_sound_volume = self.target_sound_volume
        event_data = {
            # Lets multiple cards on one dashboard play a ring only once.
            "event_id": secrets.token_hex(8),
            "entry_id": self.entry.entry_id,
            "camera_entity": self.camera_entity,
            "dashboard_path": self.dashboard_path,
            "external_base_url": self.external_base_url,
            "targets": event_targets,
            "auto_open_return_seconds": self.auto_open_return_seconds,
            "source": source,
            "target_sound_url": target_sound_url,
            "target_sound_volume": target_sound_volume,
        }
        self.hass.bus.async_fire(EVENT_UNIFI_DOORBELL, event_data)
        await self.async_send_notification()
        await self.async_send_speaker_alert()
        return event_data

    def _api_key(self) -> str:
        direct = self.config.get(CONF_UNIFI_API_KEY)
        if isinstance(direct, str) and direct.strip():
            value = direct.strip()
        else:
            secret_name = self.config.get(CONF_UNIFI_API_KEY_SECRET)
            if isinstance(secret_name, str) and secret_name.strip():
                name = secret_name.strip()
                if name.startswith(SECRET_PREFIX):
                    name = name[len(SECRET_PREFIX) :].strip()
                value = _read_secret_file(self.hass, name) or ""
            else:
                value = ""
        if value.startswith(SECRET_PREFIX):
            value = _read_secret_file(self.hass, value[len(SECRET_PREFIX) :].strip()) or ""
        return value

    async def async_start_talkback(self, client_id: str) -> dict[str, Any]:
        """Create a UniFi talkback session and start the local encoder."""
        if not self.talkback_enabled:
            raise DoorbellLiveError("Talkback is disabled in the integration options")

        camera_id = str(self.config.get(CONF_UNIFI_CAMERA_ID) or "").strip()
        ffmpeg_path = str(self.config.get(CONF_FFMPEG_PATH) or "").strip() or None

        try:
            if self.unifi_mode == UNIFI_MODE_SIMPLE:
                info = await async_create_talkback_session_from_integration(
                    self.hass,
                    camera_entity=self.camera_entity,
                    camera_id=camera_id,
                )
            elif self.unifi_mode == UNIFI_MODE_STANDALONE:
                info = await async_create_talkback_session(
                    self.hass,
                    console_url=str(
                        self.config.get(CONF_UNIFI_CONSOLE_URL) or ""
                    ).strip(),
                    camera_id=camera_id,
                    api_key=self._api_key(),
                    verify_ssl=bool(
                        self.config.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
                    ),
                )
            else:  # pragma: no cover - normalize_unifi_mode prevents this
                raise UniFiTalkbackError(f"Unknown UniFi mode: {self.unifi_mode}")
        except UniFiTalkbackError as err:
            raise DoorbellLiveError(str(err)) from err

        session_id = secrets.token_urlsafe(18)
        session = TalkbackSession(
            session_id=session_id,
            rtp_url=info.rtp_url,
            sampling_rate=info.sampling_rate,
            ffmpeg_path=ffmpeg_path,
        )
        await session.async_start()
        self.talkbacks[session_id] = session
        self.hass.bus.async_fire(
            EVENT_TALK_STATE,
            {
                "entry_id": self.entry.entry_id,
                "client_id": client_id,
                "session_id": session_id,
                "state": "talking",
            },
        )
        return {"session_id": session_id, "sampling_rate": info.sampling_rate}

    async def async_write_talkback(
        self,
        *,
        session_id: str,
        client_id: str,
        chunk: str,
    ) -> None:
        session = self.talkbacks.get(session_id)
        if session is None:
            raise DoorbellLiveError("Unknown talkback session")
        owner = self.hass.data.get(DATA_CLIENTS, {}).get(session_id)
        if owner and owner != client_id:
            raise DoorbellLiveError("Talkback session belongs to another client")
        try:
            pcm = base64.b64decode(chunk, validate=True)
        except (binascii.Error, ValueError) as err:
            raise DoorbellLiveError("Invalid audio chunk") from err
        await session.async_write(pcm)

    async def async_stop_talkback(self, *, session_id: str | None = None, client_id: str | None = None) -> None:
        if session_id:
            session_ids = [session_id] if session_id in self.talkbacks else []
        elif client_id:
            session_ids = [
                key for key, value in self.hass.data.get(DATA_CLIENTS, {}).items() if value == client_id
            ]
        else:
            session_ids = list(self.talkbacks)

        for key in session_ids:
            session = self.talkbacks.pop(key, None)
            self.hass.data.get(DATA_CLIENTS, {}).pop(key, None)
            if session is None:
                continue
            await session.async_close()
            self.hass.bus.async_fire(
                EVENT_TALK_STATE,
                {
                    "entry_id": self.entry.entry_id,
                    "client_id": client_id,
                    "session_id": key,
                    "state": "idle",
                },
            )

    def bind_session(self, session_id: str, client_id: str) -> None:
        self.hass.data.setdefault(DATA_CLIENTS, {})[session_id] = client_id
