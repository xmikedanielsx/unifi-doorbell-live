"""Config and options flows for Doorbell Live."""

from __future__ import annotations

from pathlib import Path
import shutil
import time
from typing import Any
from uuid import uuid4

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    AUDIO_STORAGE_DIR,
    AUDIO_URL_PREFIX,
    CONF_ALERT_ENABLED,
    CONF_ALERT_SOUND_UPLOAD,
    CONF_ALERT_SOUND_URL,
    CONF_ALERT_SPEAKERS,
    CONF_ALERT_VOLUME,
    CONF_AUTO_OPEN_TARGETS,
    CONF_AUTO_OPEN_RETURN_SECONDS,
    CONF_CAMERA_ENTITY,
    CONF_DASHBOARD_PATH,
    CONF_DEFAULT_MUTED,
    CONF_DOORBELL_ENTITIES,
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
    CONF_TARGET_SOUND_ENABLED,
    CONF_TARGET_SOUND_UPLOAD,
    CONF_TARGET_SOUND_URL,
    CONF_TARGET_SOUND_VOLUME,
    CONF_UNIFI_API_KEY,
    CONF_UNIFI_API_KEY_SECRET,
    CONF_UNIFI_CAMERA_ID,
    CONF_UNIFI_CONSOLE_URL,
    CONF_UNIFI_MODE,
    CONF_VERIFY_SSL,
    DEFAULT_ALERT_ENABLED,
    DEFAULT_ALERT_VOLUME,
    DEFAULT_AUTO_OPEN_RETURN_SECONDS,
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
    DEFAULT_TARGET_SOUND_ENABLED,
    DEFAULT_TARGET_SOUND_VOLUME,
    DEFAULT_TALKBACK_ENABLED,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    MAX_AUTO_OPEN_RETURN_SECONDS,
    MODES,
    UNIFI_MODES,
    UNIFI_MODE_STANDALONE,
    normalize_auto_open_return_seconds,
    normalize_entity_ids,
    normalize_notify_services,
)
from .unifi import async_discover_unifi_doorbells
from .unifi_mode import normalize_unifi_mode

MAX_AUDIO_BYTES = 10 * 1024 * 1024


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


def _volume() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0,
            max=1,
            step=0.05,
            mode=selector.NumberSelectorMode.SLIDER,
        )
    )


def _return_seconds() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0,
            max=MAX_AUTO_OPEN_RETURN_SECONDS,
            step=5,
            mode=selector.NumberSelectorMode.SLIDER,
        )
    )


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
                CONF_AUTO_OPEN_RETURN_SECONDS,
                default=normalize_auto_open_return_seconds(
                    defaults.get(
                        CONF_AUTO_OPEN_RETURN_SECONDS,
                        DEFAULT_AUTO_OPEN_RETURN_SECONDS,
                    )
                ),
            ): _return_seconds(),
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
            vol.Optional(
                CONF_TARGET_SOUND_ENABLED,
                default=defaults.get(
                    CONF_TARGET_SOUND_ENABLED, DEFAULT_TARGET_SOUND_ENABLED
                ),
            ): bool,
            vol.Optional(
                CONF_TARGET_SOUND_URL,
                default=defaults.get(CONF_TARGET_SOUND_URL, ""),
            ): str,
            vol.Optional(CONF_TARGET_SOUND_UPLOAD): selector.FileSelector(
                selector.FileSelectorConfig(accept=".mp3,audio/mpeg")
            ),
            vol.Optional(
                CONF_TARGET_SOUND_VOLUME,
                default=defaults.get(
                    CONF_TARGET_SOUND_VOLUME, DEFAULT_TARGET_SOUND_VOLUME
                ),
            ): _volume(),
            vol.Optional(
                CONF_ALERT_ENABLED,
                default=defaults.get(CONF_ALERT_ENABLED, DEFAULT_ALERT_ENABLED),
            ): bool,
            vol.Optional(
                CONF_ALERT_SPEAKERS,
                default=defaults.get(CONF_ALERT_SPEAKERS, []),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player", multiple=True)
            ),
            vol.Optional(
                CONF_ALERT_SOUND_URL,
                default=defaults.get(CONF_ALERT_SOUND_URL, ""),
            ): str,
            vol.Optional(CONF_ALERT_SOUND_UPLOAD): selector.FileSelector(
                selector.FileSelectorConfig(accept=".mp3,audio/mpeg")
            ),
            vol.Optional(
                CONF_ALERT_VOLUME,
                default=defaults.get(CONF_ALERT_VOLUME, DEFAULT_ALERT_VOLUME),
            ): _volume(),
        }
    )


def _discovery_schema(
    defaults: dict[str, Any], doorbells: list[dict[str, str]]
) -> vol.Schema:
    entity_ids = [item["entity_id"] for item in doorbells]
    fields: dict[Any, Any] = {}
    for key, validator in _schema(defaults).schema.items():
        if getattr(key, "schema", None) == CONF_CAMERA_ENTITY:
            continue
        fields[key] = validator
    fields[
        vol.Optional(CONF_DOORBELL_ENTITIES, default=entity_ids)
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(
            domain="camera", multiple=True, include_entities=entity_ids
        )
    )
    return vol.Schema(fields)


def _store_uploaded_mp3(hass: Any, file_id: str, prefix: str) -> str:
    """Copy a config-flow upload into /config/www and return its HA URL."""
    with process_uploaded_file(hass, file_id) as uploaded:
        if uploaded.suffix.lower() != ".mp3":
            raise ValueError("Only MP3 files are supported")
        if uploaded.stat().st_size > MAX_AUDIO_BYTES:
            raise ValueError("The MP3 file is too large")
        directory = Path(hass.config.path(*AUDIO_STORAGE_DIR.split("/")))
        directory.mkdir(parents=True, exist_ok=True)
        filename = f"{prefix}-{uuid4().hex}.mp3"
        shutil.copyfile(uploaded, directory / filename)
    return f"{AUDIO_URL_PREFIX}/{filename}?v={int(time.time())}"


def _coerce_volume(value: Any, default: float) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return min(1.0, max(0.0, result))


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

    async def _async_clean_user_input(
        self, user_input: dict[str, Any]
    ) -> dict[str, Any]:
        data = dict(user_input)

        target_upload = data.pop(CONF_TARGET_SOUND_UPLOAD, None)
        if target_upload:
            data[CONF_TARGET_SOUND_URL] = await self.hass.async_add_executor_job(
                _store_uploaded_mp3, self.hass, target_upload, "target_sound"
            )
        alert_upload = data.pop(CONF_ALERT_SOUND_UPLOAD, None)
        if alert_upload:
            data[CONF_ALERT_SOUND_URL] = await self.hass.async_add_executor_job(
                _store_uploaded_mp3, self.hass, alert_upload, "alert_sound"
            )

        cleaned: dict[str, Any] = {}
        for key, value in data.items():
            if value is None:
                continue
            if key in (
                CONF_UNIFI_API_KEY,
                CONF_UNIFI_API_KEY_SECRET,
                CONF_FFMPEG_PATH,
                CONF_TARGET_SOUND_URL,
                CONF_ALERT_SOUND_URL,
            ) and value == "":
                continue
            cleaned[key] = value

        if CONF_AUTO_OPEN_TARGETS in cleaned:
            cleaned[CONF_AUTO_OPEN_TARGETS] = _text_to_targets(
                cleaned[CONF_AUTO_OPEN_TARGETS]
            )
        if CONF_AUTO_OPEN_RETURN_SECONDS in cleaned:
            cleaned[CONF_AUTO_OPEN_RETURN_SECONDS] = (
                normalize_auto_open_return_seconds(
                    cleaned[CONF_AUTO_OPEN_RETURN_SECONDS]
                )
            )
        if CONF_NOTIFY_SERVICES in cleaned:
            cleaned[CONF_NOTIFY_SERVICES] = normalize_notify_services(
                cleaned[CONF_NOTIFY_SERVICES]
            )
        if CONF_ALERT_SPEAKERS in cleaned:
            cleaned[CONF_ALERT_SPEAKERS] = normalize_entity_ids(
                cleaned[CONF_ALERT_SPEAKERS]
            )
        if CONF_TARGET_SOUND_VOLUME in cleaned:
            cleaned[CONF_TARGET_SOUND_VOLUME] = _coerce_volume(
                cleaned[CONF_TARGET_SOUND_VOLUME], DEFAULT_TARGET_SOUND_VOLUME
            )
        if CONF_ALERT_VOLUME in cleaned:
            cleaned[CONF_ALERT_VOLUME] = _coerce_volume(
                cleaned[CONF_ALERT_VOLUME], DEFAULT_ALERT_VOLUME
            )
        cleaned[CONF_UNIFI_MODE] = normalize_unifi_mode(
            cleaned.get(CONF_UNIFI_MODE), cleaned
        )
        return cleaned

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        return self.async_show_menu(
            step_id="user", menu_options=["discover", "manual"]
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                data = await self._async_clean_user_input(user_input)
            except ValueError:
                errors["base"] = "invalid_audio"
            else:
                errors = _validate_input(data)
                if not errors:
                    camera_entity = data.get(CONF_CAMERA_ENTITY, "")
                    if camera_entity:
                        await self.async_set_unique_id(camera_entity)
                        self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=data.get(CONF_NAME, DEFAULT_NAME),
                        data=data,
                    )
        return self.async_show_form(
            step_id="manual", data_schema=_schema({}), errors=errors
        )

    async def async_step_discover(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        doorbells = await async_discover_unifi_doorbells(self.hass)
        if not doorbells:
            return self.async_abort(reason="no_doorbells")

        errors: dict[str, str] = {}
        if user_input is not None:
            selected = user_input.get(CONF_DOORBELL_ENTITIES) or []
            if isinstance(selected, str):
                selected = [selected]
            if not selected:
                errors[CONF_DOORBELL_ENTITIES] = "select_doorbell"
            else:
                try:
                    data = await self._async_clean_user_input(
                        {
                            key: value
                            for key, value in user_input.items()
                            if key != CONF_DOORBELL_ENTITIES
                        }
                    )
                except ValueError:
                    errors["base"] = "invalid_audio"
                else:
                    errors = _validate_input(data)
                    if not errors:
                        by_id = {item["entity_id"]: item for item in doorbells}
                        existing = {
                            entry.unique_id
                            for entry in self._async_current_entries()
                            if entry.unique_id
                        }
                        candidates = [
                            by_id[entity_id]
                            for entity_id in selected
                            if entity_id in by_id and entity_id not in existing
                        ]
                        if not candidates:
                            return self.async_abort(reason="already_configured")

                        for info in candidates[1:]:
                            extra = dict(data)
                            extra[CONF_CAMERA_ENTITY] = info["entity_id"]
                            if info["camera_id"]:
                                extra[CONF_UNIFI_CAMERA_ID] = info["camera_id"]
                            extra[CONF_NAME] = (
                                f"{data.get(CONF_NAME, DEFAULT_NAME)} - {info['name']}"
                            )
                            await self.hass.config_entries.flow.async_init(
                                DOMAIN,
                                context={"source": "import"},
                                data=extra,
                            )

                        first = candidates[0]
                        data[CONF_CAMERA_ENTITY] = first["entity_id"]
                        if first["camera_id"]:
                            data[CONF_UNIFI_CAMERA_ID] = first["camera_id"]
                        if len(candidates) > 1:
                            data[CONF_NAME] = (
                                f"{data.get(CONF_NAME, DEFAULT_NAME)} - {first['name']}"
                            )
                        else:
                            data[CONF_NAME] = data.get(CONF_NAME) or first["name"]
                        await self.async_set_unique_id(first["entity_id"])
                        return self.async_create_entry(
                            title=data[CONF_NAME], data=data
                        )

        return self.async_show_form(
            step_id="discover",
            data_schema=_discovery_schema({}, doorbells),
            errors=errors,
        )

    async def async_step_import(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        data = await self._async_clean_user_input(user_input or {})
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
        return DoorbellLiveOptionsFlow()


class DoorbellLiveOptionsFlow(config_entries.OptionsFlow):
    """Handle Doorbell Live options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        defaults = {**self.config_entry.data, **self.config_entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                data = await self._async_clean_user_input(user_input, defaults)
            except ValueError:
                errors["base"] = "invalid_audio"
            else:
                errors = _validate_input(data)
                if not errors:
                    return self.async_create_entry(title="", data=data)

        return self.async_show_form(
            step_id="init", data_schema=_schema(defaults), errors=errors
        )

    async def _async_clean_user_input(
        self, user_input: dict[str, Any], defaults: dict[str, Any]
    ) -> dict[str, Any]:
        data = dict(user_input)

        target_upload = data.pop(CONF_TARGET_SOUND_UPLOAD, None)
        if target_upload:
            data[CONF_TARGET_SOUND_URL] = await self.hass.async_add_executor_job(
                _store_uploaded_mp3, self.hass, target_upload, "target_sound"
            )
        alert_upload = data.pop(CONF_ALERT_SOUND_UPLOAD, None)
        if alert_upload:
            data[CONF_ALERT_SOUND_URL] = await self.hass.async_add_executor_job(
                _store_uploaded_mp3, self.hass, alert_upload, "alert_sound"
            )

        cleaned: dict[str, Any] = {}
        for key, value in data.items():
            if value is None:
                continue
            if key in (
                CONF_UNIFI_API_KEY,
                CONF_UNIFI_API_KEY_SECRET,
                CONF_FFMPEG_PATH,
                CONF_TARGET_SOUND_URL,
                CONF_ALERT_SOUND_URL,
            ) and value == "":
                continue
            cleaned[key] = value

        if CONF_AUTO_OPEN_TARGETS in cleaned:
            cleaned[CONF_AUTO_OPEN_TARGETS] = _text_to_targets(
                cleaned[CONF_AUTO_OPEN_TARGETS]
            )
        if CONF_AUTO_OPEN_RETURN_SECONDS in cleaned:
            cleaned[CONF_AUTO_OPEN_RETURN_SECONDS] = (
                normalize_auto_open_return_seconds(
                    cleaned[CONF_AUTO_OPEN_RETURN_SECONDS]
                )
            )
        if CONF_NOTIFY_SERVICES in cleaned:
            cleaned[CONF_NOTIFY_SERVICES] = normalize_notify_services(
                cleaned[CONF_NOTIFY_SERVICES]
            )
        if CONF_ALERT_SPEAKERS in cleaned:
            cleaned[CONF_ALERT_SPEAKERS] = normalize_entity_ids(
                cleaned[CONF_ALERT_SPEAKERS]
            )
        if CONF_TARGET_SOUND_VOLUME in cleaned:
            cleaned[CONF_TARGET_SOUND_VOLUME] = _coerce_volume(
                cleaned[CONF_TARGET_SOUND_VOLUME], DEFAULT_TARGET_SOUND_VOLUME
            )
        if CONF_ALERT_VOLUME in cleaned:
            cleaned[CONF_ALERT_VOLUME] = _coerce_volume(
                cleaned[CONF_ALERT_VOLUME], DEFAULT_ALERT_VOLUME
            )
        cleaned[CONF_UNIFI_MODE] = normalize_unifi_mode(
            cleaned.get(CONF_UNIFI_MODE), cleaned
        )
        return cleaned
