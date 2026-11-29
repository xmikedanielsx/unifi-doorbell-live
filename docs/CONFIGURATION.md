# Configuration

## Modes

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

## Main options

```yaml
mode: proxied
name: Front Door
camera_entity: camera.front_door_high
dashboard_path: /dashboard-doorbell
external_base_url: https://ha.example.com
```

- `camera_entity`: HA camera entity used by the card.
- `dashboard_path`: relative HA dashboard path.
- `external_base_url`: used by automation notifications. Do not put tokens in it.

## UniFi talkback

```yaml
unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api
talkback_enabled: true
verify_ssl: false
```

If you use the UI config flow, you may paste the API key directly into `unifi_api_key`, but YAML plus `!secret` is preferred.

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
show_meters: true
```

The stream starts muted. The microphone is never enabled until the card asks for permission.

## Testing

Call:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  source: test
```

All targeted dashboards should open the modal.
