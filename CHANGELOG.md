# Changelog

## 1.1.7

- Fixed the integration options dialog on newer Home Assistant versions.

## 1.1.6

- Added built-in Home Assistant notifications sent by `doorbell_live.unifi_protect_doorbell`.
- Notification services, title, message, icon, tag, and channel are configured in the integration options or YAML.
- Added a **Doorbell notifications** switch entity to turn the built-in notification on or off from the HA UI.
- Default notification text and a doorbell icon are provided and can be changed.
- Notification targets are configured separately; the action's `targets` field still only controls auto-open.

## 1.1.5

- Added a simple step-by-step HACS install guide covering both repositories and both Simple and Standalone modes.
- Auto-open targets can now be entered comma-separated or one per line in the multiline options field.
- Removed the obsolete `show_meters` option and the stale bundled card copy; install the card from its own HACS repository.
- Default dashboard path is now `/doorbell-main`, matching the install guide.

## 1.1.4

- Store client `last_seen` as a timestamp.

## 1.1.3

- Move YAML configuration loading off the event loop.

## 1.1.2

- Fix YAML bootstrap and align the reported integration version.

## 1.1.1

- Fixed the `SupportsResponse` import for Home Assistant 2026.8.1.
- The config flow now loads correctly so the integration can be added from **Settings -> Devices & services**.

## 1.1.0

- Added `unifi_mode: simple` (default) to reuse the configured Home Assistant UniFi Protect integration.
- Simple mode discovers the console host, stored API key, and camera ID from HA; no console URL or API key is required in Doorbell Live.
- Kept `unifi_mode: standalone` for explicit console URL, camera ID, and API key.
- Legacy configs that contain standalone credentials are inferred as standalone automatically.
- Added config-flow and YAML support for the new mode, plus updated HACS documentation.

## 1.0.0

- Initial Home Assistant integration and Lovelace card.
- Local/proxied/cloud/auto modes.
- YAML config file with `!secret` support.
- UniFi Protect doorbell service and authenticated event.
- Explicit auto-open target allowlist.
- Browser talkback through HA WebSocket to UniFi Protect.
- Audio and mic meters.
- 80vw/80vh doorbell modal.
- Notification deep-link support with `?doorbell=1` (`?ring=1` alias retained).
