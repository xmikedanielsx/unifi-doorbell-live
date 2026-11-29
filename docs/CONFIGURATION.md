# Configuration

To bootstrap from YAML, keep `doorbell_live:` in `configuration.yaml` and place your settings in `/config/doorbell_live.yaml`. The file is imported only when no config entry exists; later YAML edits do not update an existing entry.

There are two independent mode settings:

- `mode` controls how URLs are presented to the browser and in notifications.
- `unifi_mode` controls how Doorbell Live reaches UniFi Protect for talkback.

## URL modes

```yaml
mode: auto
```

| Mode | Use when |
| --- | --- |
| `local` | HA and UniFi are on the same LAN. |
| `proxied` | HA is public through your own reverse proxy, for example `https://ha.example.com`. |
| `cloud` | You use Nabu Casa / Home Assistant Cloud for remote access. |
| `auto` | Relative URLs inside HA, `external_base_url` for notifications. Recommended. |

`mode` is descriptive and is exposed to the card. All API work still happens inside Home Assistant.

## Unifi connection modes

```yaml
unifi_mode: simple
```

| Mode | Use when |
| --- | --- |
| `simple` | Recommended. The Home Assistant UniFi Protect integration is already configured. Doorbell Live reuses its discovered console host, stored API key, and camera list. |
| `standalone` | You want to supply the console URL, camera ID, and API key yourself. |

### Simple mode

Requirements:

- the Home Assistant **UniFi Protect** integration is set up and loaded,
- the camera entity in `camera_entity` belongs to that integration, or a single UniFi camera exists,
- talkback is enabled.

The console URL is detected from the loaded HA integration. The camera ID is derived from the UniFi camera entity's registry `unique_id` (normally `{mac}_{channel}`) and matched against the integration's camera list. You can override discovery with:

```yaml
unifi_camera_id: !secret unifi_camera_id
```

You do **not** need `unifi_console_url`, `unifi_api_key`, `unifi_api_key_secret`, or `verify_ssl` in simple mode. Those values, if present, are ignored.

### Standalone mode

```yaml
unifi_mode: standalone
unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api
talkback_enabled: true
verify_ssl: false
```

The console URL must be reachable from the HA host. In the UI config flow you may paste the API key directly into `unifi_api_key`, but YAML plus `!secret` is preferred.

## Main options

```yaml
mode: auto
unifi_mode: simple
name: Front Door
camera_entity: camera.front_door
dashboard_path: /unifi-doorbells
external_base_url: https://ha.example.com
```

- `camera_entity`: HA camera entity used by the card.
- `dashboard_path`: relative HA dashboard path.
- `external_base_url`: used by automation notifications. Do not put tokens in it.

## Auto-open targets

Use the Home Assistant device ID for each tablet or phone:

1. Go to **Settings → Devices & services → Devices**.
2. Search for the device name and click it.
3. The URL is `/config/devices/device/<device-id>`; copy the hex ID after the last `/`.
4. Alternatively, go to **Entities**, search the device's `device_tracker` entity, click it, then click **Device** and copy the ID from the URL.

Put that ID in both the integration and the card on that device:

```yaml
# integration
auto_open_targets:
  - 0123456789abcdef0123456789abcdef
auto_open_return_seconds: 30
```

```yaml
# card
target_id: 0123456789abcdef0123456789abcdef
```

Open the dashboard once on the device so the card registers. `doorbell_live.list_clients` is optional and admin-only if you want to confirm registration:

```yaml
action: doorbell_live.list_clients
response_variable: doorbell_clients
```

Behavior:

- The `doorbell_live_unifi_doorbell` event opens the modal only on listed clients.
- If nobody interacts before `auto_open_return_seconds`, the modal closes and the browser returns to the page it was on before the doorbell event. The default is 30 seconds; `0` disables the automatic timeout.
- Any tap, key press, or scroll cancels the timer, but closing an auto-opened modal still returns to the previous page. Notification taps are not timed.
- A card can override this value with `auto_open_return_seconds` in card YAML or the card editor.
- `?doorbell=1` opens the modal on whichever client tapped the notification.
- Manual "Open doorbell" always works.

## Audio defaults

```yaml
default_muted: true
```

The stream starts muted. The microphone is never enabled until the card asks for permission. The audio and mic level rings are always visible in the modal.

## Built-in notifications

Notification settings are separate from `auto_open_targets`. The `targets` field on `doorbell_live.unifi_protect_doorbell` only controls auto-open.

```yaml
notify_enabled: false
notify_services:
  - mobile_app_your_phone
notify_title: Someone is at the door
notify_message: Tap to open the live doorbell feed
notify_icon: mdi:doorbell-video
notify_tag: doorbell_live
notify_channel: Doorbell
notify_icon_color: "#FFFFFF"
notify_color: "#03A9F4"
```

- `notify_services`: HA notify services, with or without the `notify.` prefix.
- `notify_title` / `notify_message`: defaults are provided; change them to suit your household.
- `notify_icon`: Material Design Icon slug. `mdi:doorbell-video` marks the alert as a doorbell.
- `notify_tag`: groups repeat presses into one notification on most phones.
- `notify_channel`: Android notification channel; users control its sound and importance in device settings.
- `notify_enabled`: initial state of the **Doorbell notifications** switch. Toggle that entity in HA to control the built-in notification without editing YAML.

The deep link `/unifi-doorbells?doorbell=1` is built automatically from `dashboard_path`.

## Sounds

There are two separate sound paths. Upload the MP3 in the integration options to copy it into `/config/www/doorbell_live`. The stored URL is returned in the doorbell event for browser targets and sent to HA speakers for alerts.

```yaml
target_sound_enabled: false
target_sound_url: /local/doorbell_live/target_sound-example.mp3
target_sound_volume: 0.8

alert_enabled: false
alert_speakers:
  - media_player.kitchen_speaker
alert_sound_url: /local/doorbell_live/alert_sound-example.mp3
alert_volume: 0.8
```

- `target_sound_enabled`: controls the **Doorbell target sound** switch. When enabled, the card on each allowlisted auto-open target plays `target_sound_url`. Browsers may require one prior tap/click on the dashboard before they allow unmuted playback.
- `alert_enabled`: controls the **Doorbell speaker alerts** switch. When enabled, Music Assistant players use `music_assistant.play_announcement`, which restores the current song, position, and volume after the alert. Other players request announcement playback with `media_player.play_media`, falling back to `volume_set` + `play_media` when announcement support is unavailable.
- `alert_speakers`: one or more HA `media_player` entity IDs. Some speakers need an absolute URL; set `external_base_url` so the relative `/local/...` URL is expanded.
- MP3s are static files under HA's `www` folder. They are not camera streams and are not secret, so do not put sensitive audio in them.

## Multiple doorbells

In Simple mode, choose **Discover doorbells** when adding the integration. It finds UniFi Protect doorbell cameras and creates one hub per selected camera. Each hub keeps its own notification settings, sound files, switches, and auto-open targets.

To fire only one doorbell, add `camera_entity` or `entry_id` to the service call:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  camera_entity: camera.front_door
```

Use `doorbell_live.list_doorbells` to see the configured hubs and their entry IDs. Add `entry_id` to the card YAML when several doorbells share one dashboard.

## Testing

Call:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  source: test
```

All targeted dashboards should open the modal.
