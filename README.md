# UniFi Protect Doorbell Live

A Home Assistant custom integration and Lovelace card for a HA-hosted doorbell dashboard:

- live doorbell video through a Home Assistant camera entity,
- browser audio from the HA camera stream when the camera stream carries audio,
- hold-style talkback from the browser microphone through authenticated HA WebSocket to UniFi Protect,
- audio and mic meters,
- doorbell modal at roughly `80vw x 80vh`,
- notification deep links such as `/dashboard-doorbell?doorbell=1`,
- explicit auto-open target allowlist,
- local, public proxied, and HA Cloud modes.

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=xmikedanielsx&repository=unifi-doorbell-live&category=integration)

No public stream URL is created. No token is placed in the dashboard URL. Everything runs through Home Assistant authentication.

## Architecture

```text
UniFi Protect doorbell press
  -> Home Assistant automation
  -> snapshot / notification / announcement
  -> doorbell_live.unifi_protect_doorbell
  -> authenticated HA event
  -> approved dashboard client opens modal

Browser mic
  -> HTTPS/WSS Home Assistant WebSocket
  -> Doorbell Live integration
  -> ffmpeg Opus encoder
  -> UniFi Protect talkback RTP session
```



## Install

See [docs/INSTALL.md](docs/INSTALL.md).

Short version:

1. Install the custom integration from Marketplace/HACS or copy `custom_components/doorbell_live`.
2. Add the card repository [unifi-doorbell-live-card](https://github.com/xmikedanielsx/unifi-doorbell-live-card) as a Marketplace dashboard/plugin repository, or copy `www/community/doorbell-live` manually.
3. Add `/local/community/unifi-doorbell-live-card/doorbell-live-card.js` as a JavaScript module resource.
4. Create `/config/doorbell_live.yaml` from [sample/doorbell_live.yaml](sample/doorbell_live.yaml), or configure the integration from **Settings -> Devices & services**.
5. Add [dashboards/doorbell.yaml](dashboards/doorbell.yaml) as a dashboard with path `dashboard-doorbell`.

## Modes

| Mode | Meaning |
| --- | --- |
| `local` | HA and UniFi are on the same LAN. Notifications use the internal URL unless you set `external_base_url`. |
| `proxied` | Your own public reverse proxy, for example `https://ha.example.com`. HA Cloud is not required. |
| `cloud` | Nabu Casa / Home Assistant Cloud external URL. |
| `auto` | Use relative URLs in the browser and `external_base_url` for notifications. Good default. |

## Config file

The integration reads `/config/doorbell_live.yaml` at startup and imports it as a config entry if one does not already exist.

```yaml
mode: proxied
camera_entity: camera.front_door_high
dashboard_path: /dashboard-doorbell
external_base_url: https://ha.example.com

unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api

talkback_enabled: true
verify_ssl: false

auto_open_targets:
  - kitchen-tablet
  - entry-tablet
```

You can also configure everything from the UI. Use secrets in YAML for anything sensitive.

## Auto-open targets

Each browser/tablet registers a stable client ID with HA the first time it loads the card. To find IDs, call the action:

```yaml
action: doorbell_live.list_clients
```

`list_clients` is admin-only. Put the desired IDs in `auto_open_targets`.

When `doorbell_live.unifi_protect_doorbell` fires, only those clients open automatically. A notification tap still opens the dashboard on the device that tapped it because the URL contains `?doorbell=1`.

## Notification example

Use a relative URL so the Companion App opens the dashboard inside the app:

```yaml
data:
  title: Someone is at the door
  message: Tap to open the live doorbell feed
  data:
    url: /dashboard-doorbell?doorbell=1
    clickAction: /dashboard-doorbell?doorbell=1
    actions:
      - action: URI
        title: Open Doorbell
        uri: /dashboard-doorbell?doorbell=1
```

A full `https://...` URL may open an external browser instead of the Companion App.

## Talkback

Talkback requires:

- `talkback_enabled: true`,
- UniFi console URL reachable from the HA host,
- UniFi API key with Protect camera access,
- UniFi camera ID,
- `ffmpeg` available in the HA environment,
- HTTPS for microphone access except on localhost.

See [docs/TALKBACK.md](docs/TALKBACK.md).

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
