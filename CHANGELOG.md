# Changelog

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
