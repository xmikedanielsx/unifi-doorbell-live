# Security model

## No public stream endpoint

The project does not expose a public camera URL. The card uses normal Home Assistant frontend APIs and WebSocket commands.

Do not forward UniFi RTSPS, UniFi console admin, or go2rtc port `1984`.

## HA authentication

- Dashboard access uses normal Home Assistant auth.
- WebSocket commands use the browser's HA session.
- Talkback commands require an admin user.
- No token is placed in a dashboard URL.
- `?doorbell=1` is only a UI flag. It grants no access. `?ring=1` remains accepted as an alias.

## Secrets

Use `!secret` values in `/config/doorbell_live.yaml`.

```yaml
unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api
```

The browser never receives the UniFi API key. HA reads it only when creating a talkback session.

## Search engines

The dashboard is behind HA auth, so unauthenticated crawlers cannot see content. Also add `noindex` headers at your reverse proxy. See [PROXY.md](PROXY.md).

## Browser microphone

Microphone access requires:

- HTTPS, except on localhost,
- browser permission,
- an admin HA user for talkback.

Closing the modal stops the microphone and talkback encoder.
