"""Constants for Doorbell Live."""

from __future__ import annotations

import math
from typing import Any

DOMAIN = "doorbell_live"
TITLE = "UniFi Protect Doorbell Live"

VERSION = "1.2.3"

EVENT_UNIFI_DOORBELL = "doorbell_live_unifi_doorbell"
EVENT_TALK_STATE = "doorbell_live_talk_state"

SERVICE_UNIFI_DOORBELL = "unifi_protect_doorbell"

CONF_MODE = "mode"
CONF_NAME = "name"
CONF_CAMERA_ENTITY = "camera_entity"
CONF_DASHBOARD_PATH = "dashboard_path"
CONF_EXTERNAL_BASE_URL = "external_base_url"
CONF_UNIFI_CONSOLE_URL = "unifi_console_url"
CONF_UNIFI_API_KEY = "unifi_api_key"
CONF_UNIFI_API_KEY_SECRET = "unifi_api_key_secret"
CONF_UNIFI_CAMERA_ID = "unifi_camera_id"
CONF_UNIFI_MODE = "unifi_mode"
CONF_TALKBACK_ENABLED = "talkback_enabled"
CONF_AUTO_OPEN_TARGETS = "auto_open_targets"
CONF_AUTO_OPEN_RETURN_SECONDS = "auto_open_return_seconds"
CONF_FFMPEG_PATH = "ffmpeg_path"
CONF_VERIFY_SSL = "verify_ssl"
CONF_DEFAULT_MUTED = "default_muted"

# Notifications are configured separately from auto-open targets.
CONF_NOTIFY_ENABLED = "notify_enabled"
CONF_NOTIFY_SERVICES = "notify_services"
CONF_NOTIFY_TITLE = "notify_title"
CONF_NOTIFY_MESSAGE = "notify_message"
CONF_NOTIFY_ICON = "notify_icon"
CONF_NOTIFY_TAG = "notify_tag"
CONF_NOTIFY_CHANNEL = "notify_channel"
CONF_NOTIFY_ICON_COLOR = "notify_icon_color"
CONF_NOTIFY_COLOR = "notify_color"

# Target sound plays inside the allowlisted browser card. Speaker alerts play
# through HA media_player entities. Uploads are copied to /config/www and the
# resulting URL is stored in the *_sound_url keys.
CONF_TARGET_SOUND_ENABLED = "target_sound_enabled"
CONF_TARGET_SOUND_URL = "target_sound_url"
CONF_TARGET_SOUND_VOLUME = "target_sound_volume"
CONF_TARGET_SOUND_UPLOAD = "target_sound_upload"
CONF_ALERT_ENABLED = "alert_enabled"
CONF_ALERT_SPEAKERS = "alert_speakers"
CONF_ALERT_SOUND_URL = "alert_sound_url"
CONF_ALERT_VOLUME = "alert_volume"
CONF_ALERT_SOUND_UPLOAD = "alert_sound_upload"
CONF_DOORBELL_ENTITIES = "doorbell_entities"

AUDIO_STORAGE_DIR = "www/doorbell_live"
AUDIO_URL_PREFIX = "/local/doorbell_live"

MODE_LOCAL = "local"
MODE_PROXIED = "proxied"
MODE_CLOUD = "cloud"
MODE_AUTO = "auto"
MODES = [MODE_LOCAL, MODE_PROXIED, MODE_CLOUD, MODE_AUTO]

UNIFI_MODE_SIMPLE = "simple"
UNIFI_MODE_STANDALONE = "standalone"
UNIFI_MODES = [UNIFI_MODE_SIMPLE, UNIFI_MODE_STANDALONE]
UNIFI_MODE_ALIASES = {
    "integration": UNIFI_MODE_SIMPLE,
    "ha": UNIFI_MODE_SIMPLE,
}

DEFAULT_MODE = MODE_AUTO
DEFAULT_UNIFI_MODE = UNIFI_MODE_SIMPLE
DEFAULT_NAME = TITLE
DEFAULT_DASHBOARD_PATH = "/doorbell-main"
DEFAULT_TALKBACK_ENABLED = True
DEFAULT_VERIFY_SSL = True
DEFAULT_MUTED = True
DEFAULT_AUTO_OPEN_RETURN_SECONDS = 30
MAX_AUTO_OPEN_RETURN_SECONDS = 600

DEFAULT_NOTIFY_ENABLED = False
DEFAULT_NOTIFY_TITLE = "Someone is at the door"
DEFAULT_NOTIFY_MESSAGE = "Tap to open the live doorbell feed"
DEFAULT_NOTIFY_ICON = "mdi:doorbell-video"
DEFAULT_NOTIFY_TAG = "doorbell_live"
DEFAULT_NOTIFY_CHANNEL = "Doorbell"
DEFAULT_NOTIFY_ICON_COLOR = "#FFFFFF"
DEFAULT_NOTIFY_COLOR = "#03A9F4"

DEFAULT_TARGET_SOUND_ENABLED = False
DEFAULT_TARGET_SOUND_VOLUME = 0.8
DEFAULT_ALERT_ENABLED = False
DEFAULT_ALERT_VOLUME = 0.8

DATA_MANAGER = "manager"
DATA_CLIENTS = "clients"
DATA_UNSUBSCRIBERS = "unsubscribers"

WS_CONFIG = "doorbell_live/config"
WS_REGISTER_CLIENT = "doorbell_live/register_client"
WS_LIST_CLIENTS = "doorbell_live/list_clients"
WS_TALK_START = "doorbell_live/talk_start"
WS_TALK_CHUNK = "doorbell_live/talk_chunk"
WS_TALK_STOP = "doorbell_live/talk_stop"

SECRET_PREFIX = "!secret "


def normalize_auto_open_return_seconds(value: Any) -> int:
    """Normalize the no-interaction auto-open return delay in seconds.

    Zero keeps the modal open until the user closes it.
    """
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return DEFAULT_AUTO_OPEN_RETURN_SECONDS
    if not math.isfinite(seconds):
        return DEFAULT_AUTO_OPEN_RETURN_SECONDS
    return int(min(MAX_AUTO_OPEN_RETURN_SECONDS, max(0, round(seconds))))


def normalize_notify_service(value: Any) -> str:
    """Normalize a notify target to a full HA service name."""
    item = str(value or "").strip()
    if not item:
        return ""
    if item.startswith("notify."):
        return item
    return f"notify.{item}"


def normalize_notify_services(value: Any) -> list[str]:
    """Normalize one or more notify services from text or a list."""
    if isinstance(value, str):
        items = [item.strip() for item in value.replace("\n", ",").split(",")]
    elif isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value]
    else:
        items = [str(value).strip()]

    result: list[str] = []
    for item in items:
        service = normalize_notify_service(item)
        if service and service not in result:
            result.append(service)
    return result


def normalize_entity_ids(value: Any) -> list[str]:
    """Normalize one or more Home Assistant entity IDs."""
    if isinstance(value, str):
        items = [item.strip() for item in value.replace("\n", ",").split(",")]
    elif isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value]
    else:
        items = [str(value).strip()]

    result: list[str] = []
    for item in items:
        if item and item not in result:
            result.append(item)
    return result
