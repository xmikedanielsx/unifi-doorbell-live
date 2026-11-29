"""Helpers for selecting the UniFi connection mode."""

from __future__ import annotations

from typing import Any

from .const import (
    CONF_UNIFI_API_KEY,
    CONF_UNIFI_API_KEY_SECRET,
    CONF_UNIFI_CONSOLE_URL,
    CONF_UNIFI_MODE,
    DEFAULT_UNIFI_MODE,
    UNIFI_MODE_ALIASES,
    UNIFI_MODE_STANDALONE,
    UNIFI_MODES,
)


def normalize_unifi_mode(
    value: Any = None,
    config: dict[str, Any] | None = None,
) -> str:
    """Return the canonical UniFi mode, inferring legacy configs when needed."""
    mode = str(value or "").strip().lower()
    if mode in UNIFI_MODE_ALIASES:
        return UNIFI_MODE_ALIASES[mode]
    if mode in UNIFI_MODES:
        return mode

    if config:
        for key in (
            CONF_UNIFI_CONSOLE_URL,
            CONF_UNIFI_API_KEY,
            CONF_UNIFI_API_KEY_SECRET,
        ):
            if str(config.get(key) or "").strip():
                return UNIFI_MODE_STANDALONE

    return DEFAULT_UNIFI_MODE
