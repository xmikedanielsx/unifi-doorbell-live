# Talkback

## Flow

```text
Browser microphone
  -> AudioContext PCM chunks
  -> authenticated HA WebSocket
  -> Doorbell Live integration
  -> ffmpeg / libopus
  -> UniFi Protect talkback RTP session
```

This keeps UniFi credentials and the RTP target inside Home Assistant. No API key is sent to the browser.

## Requirements by mode

### Simple mode (recommended)

- `talkback_enabled: true`
- Home Assistant UniFi Protect integration configured and loaded
- camera entity from that integration, or one UniFi camera total
- `ffmpeg` with `libopus` available to Home Assistant
- HTTPS for browser microphone access
- admin HA user for talkback WebSocket commands

Simple mode calls the integration's Protect API client directly:

```python
await api.create_talkback_session_public(camera_id)
```

The integration already knows the console host and stores the API key. You do not enter a console URL or API key in Doorbell Live.

### Standalone mode

- `talkback_enabled: true`
- `unifi_mode: standalone`
- UniFi console URL reachable from the HA host
- UniFi API key with Protect camera access
- UniFi camera ID
- `ffmpeg` with `libopus` available to Home Assistant
- HTTPS for browser microphone access
- admin HA user

Standalone mode calls:

```text
POST {console}/proxy/protect/integration/v1/cameras/{camera_id}/talkback-session
X-API-KEY: ...
```

UniFi returns an `rtp://...` target and sampling rate. The integration starts ffmpeg:

```text
PCM stdin -> libopus -> RTP target
```

## API keys

The UniFi public API cannot create a new API key from an existing API key. There are two supported paths:

1. **Let HA create/reuse the key (simple mode).** Configure the Home Assistant UniFi Protect integration with a local admin user. During setup HA creates or reuses an Integrations API key and stores it in the config entry. Doorbell Live reuses that client.
2. **Create it manually (standalone mode).** In UniFi OS, open **Integrations**, add a **Protect API** integration, copy its API key, and store it in HA secrets. An API key alone cannot create another API key.

Never put an API key in a dashboard URL, a public repository, or a card config.

## Camera audio playback

The HA camera proxy MJPEG endpoint is video-only. For doorbell audio in the browser, the camera entity needs HA stream support with WebRTC or HLS carrying audio.

If your camera stream has no audio track, the audio meter will stay at zero even though talkback may still work.

## Troubleshooting

- **Talkback failed: ffmpeg was not found**  
  Set `ffmpeg_path` in `/config/doorbell_live.yaml`.

- **The Home Assistant UniFi Protect integration is not loaded**  
  Set it up in **Settings -> Devices & services**, or switch to standalone mode with explicit credentials.

- **Could not match the camera to UniFi Protect**  
  Set `unifi_camera_id` explicitly. The ID is the 24-character camera ID shown by UniFi Protect.

- **Talkback requires an admin user**  
  Use an admin HA account, or delegate an admin-only dashboard.

- **Microphone permission failed**  
  Use HTTPS and allow mic access for the HA origin.

- **No audio from the doorbell**  
  Confirm the entity supports HA stream/WebRTC and that the source has audio.
