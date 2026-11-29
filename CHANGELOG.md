# Changelog

## 1.2.3

- Documentation now explains how to copy a Home Assistant device ID from Devices/Entities and use it as the auto-open target on the card.
- UI labels and examples now refer to HA device IDs instead of generic client IDs.
- Clarified the device-ID lookup steps with ordinary example entity names.

## 1.2.2

- Added `auto_open_return_seconds` (default 30). An allowlisted auto-open target that is not touched before the timeout closes the modal and returns to the page it came from.
- Any interaction cancels only the timeout; closing an auto-opened modal still returns to the previous page.
- The new option is available in setup/options and YAML, and is sent to browser cards with each doorbell event.

## 1.2.1

- Speaker alerts now use Music Assistant announcements when the target is a Music Assistant player. The current song and its position are preserved, and the original music volume is restored after the alert.
- Music Assistant announcements use the configured **Alert speaker volume** without permanently changing the music volume.
- Other media players now request announcement playback when supported, with the existing `volume_set` + `play_media` behavior as the fallback.

## 1.2.0

- Added automatic discovery of UniFi Protect doorbells in Simple mode. Each selected doorbell gets its own hub.
- Added separate MP3 uploads for allowlisted browser targets and HA speaker alerts. Files are stored under `/config/www/doorbell_live`.
- Added `target_sound` and `speaker_alerts` switches alongside the notification switch.
- Speaker alerts call `media_player.volume_set` and `media_player.play_media` on one or more selected speakers.
- Doorbell events now include `event_id`, `entry_id`, `camera_entity`, and target-sound fields so multiple cards can route and deduplicate correctly.
- `doorbell_live.unifi_protect_doorbell` accepts `entry_id` or `camera_entity` for multi-doorbell setups.
- Added `doorbell_live.list_doorbells` to show configured hubs.
- Updated the HACS install guide, configuration reference, sample YAML, and blueprint for sounds and multiple doorbells.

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
