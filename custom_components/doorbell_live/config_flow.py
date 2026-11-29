"""Config and options flows for Doorbell Live."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_AUTO_OPEN_TARGETS,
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
    DEFAULT_TALKBACK_ENABLED,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    MODES,
    UNIFI_MODES,
    UNIFI_MODE_STANDALONE,
    normalize_notify_services,
)
from .unifi_mode import normalize_unifi_mode


def _targets_to_text(value: Any) -> str:
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(item) for item in value)
    return str(value or "")


def _text_to_targets(value: str) -> list[str]:
    # The options form is multiline, so accept one ID per line or comma-separated.
    normalized = str(value or "").replace("\n", ",")
    return [item.strip() for item in normalized.split(",") if item.strip()]


def _services_to_text(value: Any) -> str:
    return "\n".join(normalize_notify_services(value))


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)): str,
            vol.Optional(CONF_MODE, default=defaults.get(CONF_MODE, DEFAULT_MODE)): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=MODES,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="mode",
                )
            ),
            vol.Optional(
                CONF_UNIFI_MODE,
                default=normalize_unifi_mode(
                    defaults.get(CONF_UNIFI_MODE), defaults
                ),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=UNIFI_MODES,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    translation_key="unifi_mode",
                )
            ),
            vol.Optional(
                CONF_CAMERA_ENTITY,
                default=defaults.get(CONF_CAMERA_ENTITY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="camera", multiple=False)
            ),
            vol.Optional(
                CONF_DASHBOARD_PATH,
                default=defaults.get(CONF_DASHBOARD_PATH, DEFAULT_DASHBOARD_PATH),
            ): str,
            vol.Optional(
                CONF_EXTERNAL_BASE_URL,
                default=defaults.get(CONF_EXTERNAL_BASE_URL, ""),
            ): str,
            vol.Optional(
                CONF_UNIFI_CONSOLE_URL,
                default=defaults.get(CONF_UNIFI_CONSOLE_URL, ""),
            ): str,
            vol.Optional(
                CONF_UNIFI_CAMERA_ID,
                default=defaults.get(CONF_UNIFI_CAMERA_ID, ""),
            ): str,
            vol.Optional(
                CONF_UNIFI_API_KEY,
                default=defaults.get(CONF_UNIFI_API_KEY, ""),
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Optional(
                CONF_UNIFI_API_KEY_SECRET,
                default=defaults.get(CONF_UNIFI_API_KEY_SECRET, ""),
            ): str,
            vol.Optional(
                CONF_TALKBACK_ENABLED,
                default=defaults.get(CONF_TALKBACK_ENABLED, DEFAULT_TALKBACK_ENABLED),
            ): bool,
            vol.Optional(
                CONF_AUTO_OPEN_TARGETS,
                default=_targets_to_text(defaults.get(CONF_AUTO_OPEN_TARGETS, [])),
            ): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
            vol.Optional(
                CONF_FFMPEG_PATH,
                default=defaults.get(CONF_FFMPEG_PATH, ""),
            ): str,
            vol.Optional(
                CONF_VERIFY_SSL,
                default=defaults.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            ): bool,
            vol.Optional(
                CONF_DEFAULT_MUTED,
                default=defaults.get(CONF_DEFAULT_MUTED, DEFAULT_MUTED),
            ): bool,
            vol.Optional(
                CONF_NOTIFY_ENABLED,
                default=defaults.get(CONF_NOTIFY_ENABLED, DEFAULT_NOTIFY_ENABLED),
            ): bool,
            vol.Optional(
                CONF_NOTIFY_SERVICES,
                default=_services_to_text(defaults.get(CONF_NOTIFY_SERVICES, [])),
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            vol.Optional(
                CONF_NOTIFY_TITLE,
                default=defaults.get(CONF_NOTIFY_TITLE, DEFAULT_NOTIFY_TITLE),
            ): str,
            vol.Optional(
                CONF_NOTIFY_MESSAGE,
                default=defaults.get(CONF_NOTIFY_MESSAGE, DEFAULT_NOTIFY_MESSAGE),
            ): str,
            vol.Optional(
                CONF_NOTIFY_ICON,
                default=defaults.get(CONF_NOTIFY_ICON, DEFAULT_NOTIFY_ICON),
            ): str,
            vol.Optional(
                CONF_NOTIFY_TAG,
                default=defaults.get(CONF_NOTIFY_TAG, DEFAULT_NOTIFY_TAG),
            ): str,
            vol.Optional(
                CONF_NOTIFY_CHANNEL,
                default=defaults.get(CONF_NOTIFY_CHANNEL, DEFAULT_NOTIFY_CHANNEL),
            ): str,
            vol.Optional(
                CONF_NOTIFY_ICON_COLOR,
                default=defaults.get(CONF_NOTIFY_ICON_COLOR, DEFAULT_NOTIFY_ICON_COLOR),
            ): str,
            vol.Optional(
                CONF_NOTIFY_COLOR,
                default=defaults.get(CONF_NOTIFY_COLOR, DEFAULT_NOTIFY_COLOR),
            ): str,
        }
    )


def _clean_user_input(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if value is None:
            continue
        if key in (CONF_UNIFI_API_KEY, CONF_UNIFI_API_KEY_SECRET, CONF_FFMPEG_PATH) and value == "":
            continue
        cleaned[key] = value

    if CONF_AUTO_OPEN_TARGETS in cleaned:
        cleaned[CONF_AUTO_OPEN_TARGETS] = _text_to_targets(cleaned[CONF_AUTO_OPEN_TARGETS])
    if CONF_NOTIFY_SERVICES in cleaned:
        cleaned[CONF_NOTIFY_SERVICES] = normalize_notify_services(
            cleaned[CONF_NOTIFY_SERVICES]
        )
    cleaned[CONF_UNIFI_MODE] = normalize_unifi_mode(
        cleaned.get(CONF_UNIFI_MODE), cleaned
    )
    return cleaned


def _validate_input(data: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if normalize_unifi_mode(data.get(CONF_UNIFI_MODE), data) != UNIFI_MODE_STANDALONE:
        return errors
    if not str(data.get(CONF_UNIFI_CONSOLE_URL) or "").strip():
        errors[CONF_UNIFI_CONSOLE_URL] = "required_for_standalone"
    if not (
        str(data.get(CONF_UNIFI_API_KEY) or "").strip()
        or str(data.get(CONF_UNIFI_API_KEY_SECRET) or "").strip()
    ):
        errors[CONF_UNIFI_API_KEY] = "required_for_standalone"
    return errors


class DoorbellLiveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the initial Doorbell Live setup."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            data = _clean_user_input(user_input)
            errors = _validate_input(data)
            if errors:
                return self.async_show_form(
                    step_id="user", data_schema=_schema(data), errors=errors
                )
            camera_entity = data.get(CONF_CAMERA_ENTITY, "")
            if camera_entity:
                await self.async_set_unique_id(camera_entity)
                self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=data.get(CONF_NAME, DEFAULT_NAME),
                data=data,
            )

        return self.async_show_form(step_id="user", data_schema=_schema({}))

    async def async_step_import(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        data = _clean_user_input(user_input or {})
        camera_entity = data.get(CONF_CAMERA_ENTITY, "")
        if camera_entity:
            await self.async_set_unique_id(camera_entity)
            self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=data.get(CONF_NAME, DEFAULT_NAME),
            data=data,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> DoorbellLiveOptionsFlow:
        return DoorbellLiveOptionsFlow(config_entry)


class DoorbellLiveOptionsFlow(config_entries.OptionsFlow):
    """Handle Doorbell Live options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            data = _clean_user_input(user_input)
            errors = _validate_input(data)
            if errors:
                return self.async_show_form(
                    step_id="init", data_schema=_schema(data), errors=errors
                )
            return self.async_create_entry(title="", data=data)

        defaults = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(defaults))
