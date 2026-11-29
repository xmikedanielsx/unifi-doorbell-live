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
dashboard_path: /doorbell-main
external_base_url: https://ha.example.com
```

- `camera_entity`: HA camera entity used by the card.
- `dashboard_path`: relative HA dashboard path.
- `external_base_url`: used by automation notifications. Do not put tokens in it.

## Auto-open targets

The card registers a stable ID in browser local storage. To see registered clients:

```yaml
action: doorbell_live.list_clients
response_variable: doorbell_clients
```

Then:

```yaml
auto_open_targets:
  - kitchen-tablet
  - entry-tablet
```

Behavior:

- `doorbell_live.unifi_protect_doorbell` opens the modal only on listed clients.
- `?doorbell=1` opens the modal on whichever client tapped the notification.
- Manual "Open doorbell" always works.

## Audio defaults

```yaml
default_muted: true
```

The stream starts muted. The microphone is never enabled until the card asks for permission. The audio and mic level rings are always visible in the modal.

## Testing

Call:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  source: test
```

All targeted dashboards should open the modal.
