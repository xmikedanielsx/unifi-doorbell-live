# UniFi Protect Doorbell Live

A Home Assistant custom integration and Lovelace card for a HA-hosted doorbell dashboard:

- live doorbell video through a Home Assistant camera entity,
- browser audio from the HA camera stream when the camera stream carries audio,
- hold-style talkback from the browser microphone through authenticated HA WebSocket to UniFi Protect,
- audio and mic meters,
- doorbell modal at roughly `92vw x 86vh`,
- notification deep links such as `/unifi-doorbells?doorbell=1`,
- built-in HA notifications with editable title/message, a doorbell icon, and a switch entity,
- uploaded MP3 sound on allowlisted browser targets,
- uploaded MP3 alerts on one or more HA `media_player` speakers,
- explicit auto-open target allowlist,
- automatic discovery of multiple UniFi Protect doorbells in Simple mode,
- **simple mode** that reuses the existing Home Assistant UniFi Protect integration,
- standalone mode with explicit console URL, camera ID, and API key,
- local, public proxied, and HA Cloud URL modes.

No public stream URL is created. No token is placed in the dashboard URL. Everything runs through Home Assistant authentication.

[Start with the step-by-step HACS install guide](INSTALL.md). For a clean removal, see [Uninstall / clean removal](INSTALL.md#uninstall--clean-removal).

## Architecture

```text
UniFi Protect doorbell press
  -> Home Assistant automation
  -> snapshot / announcement
  -> doorbell_live.unifi_protect_doorbell
  -> built-in notify.* notification (tap opens dashboard)
  -> uploaded MP3 on HA speaker entities
  -> authenticated HA event
  -> approved dashboard client opens modal and plays target MP3

Browser mic
  -> HTTPS/WSS Home Assistant WebSocket
  -> Doorbell Live integration
  -> PyAV/libopus Opus encoder
  -> UniFi Protect talkback RTP session
```

## Install with HACS

1. In HACS, add `xmikedanielsx/unifi-doorbell-live` as a custom **Integration** repository.
2. Add `xmikedanielsx/unifi-doorbell-live-card` as a custom **Dashboard/Plugin** repository.
3. Install both repositories.
4. Restart Home Assistant if prompted.
5. Add `/hacsfiles/unifi-doorbell-live-card/doorbell-live-card.js` as a **JavaScript module** resource (HACS usually adds this for you).
6. Add the following line to `configuration.yaml` so Home Assistant loads the integration at startup:

   ```yaml
   doorbell_live:
   ```

7. Create `/config/doorbell_live.yaml` from [sample/doorbell_live.yaml](sample/doorbell_live.yaml), or configure the integration from **Settings -> Devices & services**.
8. Add [dashboards/doorbell.yaml](dashboards/doorbell.yaml) as a dashboard with path `doorbell-main`.

See the [step-by-step HACS install guide](INSTALL.md) for details.

## Modes

`mode` controls URL presentation:

| Mode | Meaning |
| --- | --- |
| `local` | HA and UniFi are on the same LAN. Notifications use the internal URL unless you set `external_base_url`. |
| `proxied` | Your own public reverse proxy, for example `https://ha.example.com`. HA Cloud is not required. |
| `cloud` | Nabu Casa / Home Assistant Cloud external URL. |
| `auto` | Use relative URLs in the browser and `external_base_url` for notifications. Good default. |

`unifi_mode` controls how talkback reaches UniFi Protect:

| Mode | Meaning |
| --- | --- |
| `simple` | Recommended. Reuses the configured Home Assistant UniFi Protect integration, including its discovered console host and stored API key. |
| `standalone` | You explicitly provide console URL, camera ID, and API key. |

The camera ID is discovered from the UniFi camera entity registry in simple mode. `unifi_camera_id` remains available as an override.

## Config file

The integration reads `/config/doorbell_live.yaml` at startup and imports it as a config entry only when no entry exists yet. Keep the `doorbell_live:` marker in `configuration.yaml`. After the first import, YAML changes do not update the existing entry; edit the entry in the UI or delete the entry and restart to re-import the file.

```yaml
mode: auto
unifi_mode: simple
camera_entity: camera.front_door
dashboard_path: /unifi-doorbells
external_base_url: https://ha.example.com

talkback_enabled: true

auto_open_targets:
  - kitchen-tablet
  - entry-tablet
auto_open_return_seconds: 30

default_muted: true

# Built-in notifications use HA notify services, not auto-open targets.
notify_enabled: false
notify_services:
  - mobile_app_your_phone
notify_title: Someone is at the door
notify_message: Tap to open the live doorbell feed
notify_icon: mdi:doorbell-video
notify_tag: doorbell_live
notify_channel: Doorbell
```

Standalone mode example:

```yaml
unifi_mode: standalone
unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api
verify_ssl: false
```

You can also configure everything from the UI. Use secrets in YAML for anything sensitive. See [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Auto-open targets

Use the Home Assistant **device ID** for each tablet or phone. Find it in **Settings → Devices & services → Devices**, search the device name, click it, and copy the hex ID from the URL (`/config/devices/device/<device-id>`). You can also open **Entities**, search the device's `device_tracker`, click it, then click **Device**.

Put that same ID in both places:

```yaml
# integration configuration
auto_open_targets:
  - 0123456789abcdef0123456789abcdef
```

```yaml
# card on that device
target_id: 0123456789abcdef0123456789abcdef
```

Open the dashboard once on that device so the card registers. `doorbell_live.list_clients` is optional and admin-only; it lets you confirm registration.

When `doorbell_live_unifi_doorbell` fires, only those clients open automatically. The action's `targets` field is for auto-open only; it never changes who receives a notification. A notification tap still opens the dashboard on the device that tapped it because the URL contains `?doorbell=1`.

Set `auto_open_return_seconds` (or **Auto-open return delay** in the UI) to close an untouched auto-opened modal and return to the previous page. The default is 30 seconds; `0` disables the automatic timeout. Any tap, key press, or scroll cancels the timer, and closing the auto-opened modal still returns to the previous page. A single card can override the hub value with `auto_open_return_seconds` in its card YAML or editor.

## Built-in notifications

Configure the notify service(s), title, message, and icon in the integration options. The default icon is `mdi:doorbell-video`, the default tag is `doorbell_live`, and the default Android channel is `Doorbell`, which users can control in their phone settings.

Turn notifications on or off with the **Doorbell notifications** switch entity. Turning it off leaves auto-open enabled.

The notification is sent by calling:

```yaml
action: doorbell_live.unifi_protect_doorbell
```

Do not add a separate `notify.*` action for the built-in notification. If you want different recipients for different events, leave the built-in switch off and use normal HA notify actions in your own automations.

The notification uses a relative URL so the Companion App opens the dashboard inside the app. A full `https://...` URL may open an external browser instead of the Companion App. No token or API key is included in the link.

## Sounds

Upload separate MP3 files in the integration options:

- **Target sound** plays in the card on each allowlisted auto-open browser when the doorbell event matches. Some browsers require one prior tap/click before unmuted playback.
- **Speaker alerts** use `music_assistant.play_announcement` on Music Assistant speakers so the current song, its position, and the original volume are restored. Other players request announcement playback with `media_player.play_media`, falling back to `volume_set` + `play_media` when announcement support is unavailable.

Both can be controlled with the **Doorbell target sound** and **Doorbell speaker alerts** switch entities. Uploaded files are copied to `/config/www/doorbell_live` and served from `/local/doorbell_live`; they are static files, not camera streams, so do not put sensitive audio in them.

## Multiple doorbells

In Simple mode, **Discover doorbells** creates one hub per UniFi Protect doorbell. Add `camera_entity` or `entry_id` to `doorbell_live.unifi_protect_doorbell` to fire one specific doorbell. Call `doorbell_live.list_doorbells` to see the configured hubs. The card also accepts an `entry_id` field when several doorbells share a dashboard.

## Talkback

Talkback requires:

- `talkback_enabled: true`,
- simple mode with a loaded HA UniFi Protect integration, or standalone mode with console URL, API key, and camera ID,
- PyAV (included with Home Assistant's `stream` integration), or an `ffmpeg` fallback,
- HTTPS for microphone access except on localhost.

See [docs/TALKBACK.md](docs/TALKBACK.md) for API key details.

## Security

See [docs/SECURITY.md](docs/SECURITY.md) and [docs/PROXY.md](docs/PROXY.md).

Highlights:

- camera/video/talkback endpoints are behind HA auth,
- talkback WebSocket commands require an admin user,
- no UniFi API key is sent to the browser,
- no token is in dashboard URLs,
- reverse proxy should send `X-Robots-Tag: noindex, nofollow, noarchive`,
- do not expose go2rtc, UniFi RTSPS, or the UniFi console admin UI publicly.

## Validation

```bash
chmod +x scripts/check.sh
./scripts/check.sh
```

## License

MIT.
