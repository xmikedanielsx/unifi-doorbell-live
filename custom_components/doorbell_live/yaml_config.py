"""Standalone YAML config support for Doorbell Live."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol
import yaml
from homeassistant.core import HomeAssistant

from .const import (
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
    CONF_NAME,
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
    DEFAULT_DASHBOARD_PATH,
    DEFAULT_MUTED,
    DEFAULT_MODE,
    DEFAULT_NAME,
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
    DEFAULT_AUTO_OPEN_RETURN_SECONDS,
    DEFAULT_TARGET_SOUND_ENABLED,
    DEFAULT_TARGET_SOUND_VOLUME,
    DEFAULT_TALKBACK_ENABLED,
    DEFAULT_VERIFY_SSL,
    MODES,
    UNIFI_MODES,
    normalize_auto_open_return_seconds,
    normalize_notify_services,
)
from .unifi_mode import normalize_unifi_mode

YAML_FILE = "doorbell_live.yaml"


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        normalized = value.replace("\n", ",")
        return [item.strip() for item in normalized.split(",") if item.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value)]


CONFIG_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
        vol.Optional(CONF_MODE, default=DEFAULT_MODE): vol.In(MODES),
        vol.Optional(CONF_CAMERA_ENTITY): str,
        vol.Optional(CONF_DASHBOARD_PATH, default=DEFAULT_DASHBOARD_PATH): str,
        vol.Optional(CONF_EXTERNAL_BASE_URL): str,
        vol.Optional(CONF_UNIFI_CONSOLE_URL): str,
        vol.Exclusive(CONF_UNIFI_API_KEY, "api_key"): str,
        vol.Exclusive(CONF_UNIFI_API_KEY_SECRET, "api_key"): str,
        vol.Optional(CONF_UNIFI_CAMERA_ID): str,
        vol.Optional(CONF_UNIFI_MODE): vol.In(UNIFI_MODES),
        vol.Optional(CONF_TALKBACK_ENABLED, default=DEFAULT_TALKBACK_ENABLED): bool,
        vol.Optional(CONF_AUTO_OPEN_TARGETS, default=[]): _as_list,
        vol.Optional(
            CONF_AUTO_OPEN_RETURN_SECONDS,
            default=DEFAULT_AUTO_OPEN_RETURN_SECONDS,
        ): normalize_auto_open_return_seconds,
        vol.Optional(CONF_FFMPEG_PATH): str,
        vol.Optional(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): bool,
        vol.Optional(CONF_DEFAULT_MUTED, default=DEFAULT_MUTED): bool,
        vol.Optional(CONF_NOTIFY_ENABLED, default=DEFAULT_NOTIFY_ENABLED): bool,
        vol.Optional(CONF_NOTIFY_SERVICES, default=[]): _as_list,
        vol.Optional(CONF_NOTIFY_TITLE, default=DEFAULT_NOTIFY_TITLE): str,
        vol.Optional(CONF_NOTIFY_MESSAGE, default=DEFAULT_NOTIFY_MESSAGE): str,
        vol.Optional(CONF_NOTIFY_ICON, default=DEFAULT_NOTIFY_ICON): str,
        vol.Optional(CONF_NOTIFY_TAG, default=DEFAULT_NOTIFY_TAG): str,
        vol.Optional(CONF_NOTIFY_CHANNEL, default=DEFAULT_NOTIFY_CHANNEL): str,
        vol.Optional(CONF_NOTIFY_ICON_COLOR, default=DEFAULT_NOTIFY_ICON_COLOR): str,
        vol.Optional(CONF_NOTIFY_COLOR, default=DEFAULT_NOTIFY_COLOR): str,
        vol.Optional(
            CONF_TARGET_SOUND_ENABLED, default=DEFAULT_TARGET_SOUND_ENABLED
        ): bool,
        vol.Optional(CONF_TARGET_SOUND_URL): str,
        vol.Optional(
            CONF_TARGET_SOUND_VOLUME, default=DEFAULT_TARGET_SOUND_VOLUME
        ): vol.Coerce(float),
        vol.Optional(CONF_ALERT_ENABLED, default=DEFAULT_ALERT_ENABLED): bool,
        vol.Optional(CONF_ALERT_SPEAKERS, default=[]): _as_list,
        vol.Optional(CONF_ALERT_SOUND_URL): str,
        vol.Optional(CONF_ALERT_VOLUME, default=DEFAULT_ALERT_VOLUME): vol.Coerce(float),
    },
    extra=vol.ALLOW_EXTRA,
)


class _SecretLoader(yaml.SafeLoader):
    """PyYAML loader that resolves Home Assistant !secret tags."""


def _build_loader(secrets: dict[str, Any]) -> type[_SecretLoader]:
    class Loader(_SecretLoader):
        pass

    def construct_secret(loader: yaml.Loader, node: yaml.Node) -> Any:
        key = loader.construct_scalar(node)
        return secrets.get(key, f"!secret {key}")

    Loader.add_constructor("!secret", construct_secret)
    return Loader


def _load_yaml_file(path: Path, loader: type[yaml.Loader]) -> dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    data = yaml.load(text, Loader=loader) or {}
    return data if isinstance(data, dict) else {}


def load_standalone_config(hass: HomeAssistant) -> dict[str, Any]:
    """Load /config/doorbell_live.yaml with !secret support."""
    secrets_path = Path(hass.config.path("secrets.yaml"))
    secrets: dict[str, Any] = {}
    if secrets_path.exists():
        try:
            raw = yaml.safe_load(secrets_path.read_text(encoding="utf-8")) or {}
            if isinstance(raw, dict):
                secrets = raw
        except Exception:
            secrets = {}

    loader = _build_loader(secrets)
    raw_config = _load_yaml_file(Path(hass.config.path(YAML_FILE)), loader)
    if not raw_config:
        return {}
    result = dict(CONFIG_SCHEMA(raw_config))
    result[CONF_UNIFI_MODE] = normalize_unifi_mode(
        result.get(CONF_UNIFI_MODE), result
    )
    result[CONF_NOTIFY_SERVICES] = normalize_notify_services(
        result.get(CONF_NOTIFY_SERVICES)
    )
    return result
