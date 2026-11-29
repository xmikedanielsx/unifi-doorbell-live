# Talkback

## Flow

```text
Browser microphone
  -> AudioContext PCM chunks
  -> authenticated HA WebSocket
  -> Doorbell Live integration
  -> PyAV/libopus Opus RTP encoder
  -> UniFi Protect talkback RTP session
```

This keeps UniFi credentials and the RTP target inside Home Assistant. No API key is sent to the browser.

## Requirements by mode

### Simple mode (recommended)

- `talkback_enabled: true`
- Home Assistant UniFi Protect integration configured and loaded
- camera entity from that integration, or one UniFi camera total
- PyAV, which Home Assistant already installs for its `stream` integration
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
- PyAV or an `ffmpeg` fallback
- HTTPS for browser microphone access
- admin HA user

Standalone mode calls:

```text
POST {console}/proxy/protect/integration/v1/cameras/{camera_id}/talkback-session
X-API-KEY: ...
```

UniFi returns an `rtp://...` target, codec, and sampling rate. Doorbell Live encodes browser PCM into Opus RTP:

```text
PCM stdin -> libopus -> RTP target
```

## Why an encoder is needed

The browser does not deliver UniFi-ready audio. It delivers raw 16-bit PCM through `AudioContext`. UniFi talkback expects Opus packets carried over RTP. Something must encode and packetize that audio in real time.

Doorbell Live uses **PyAV** first. PyAV is the same FFmpeg library binding Home Assistant already uses for camera streams, so no separate `ffmpeg` binary is normally needed. PyAV is much lighter than installing the full FFmpeg command-line package because only the library code already present in HA is used.

If PyAV is unavailable, the integration falls back to an `ffmpeg` subprocess with `libopus`. You can set `ffmpeg_path` for that fallback only.

A still smaller path would be `libopus` plus a small pure-Python RTP packetizer, or browser-side Opus encoding through WebCodecs. Those avoid FFmpeg entirely, but require a native `libopus` library or newer browser APIs. PyAV is the reliable default for HA.

## API keys

The UniFi public API cannot create a new API key from an existing API key. There are two supported paths:

1. **Let HA create/reuse the key (simple mode).** Configure the Home Assistant UniFi Protect integration with a local admin user. During setup HA creates or reuses an Integrations API key and stores it in the config entry. Doorbell Live reuses that client.
2. **Create it manually (standalone mode).** In UniFi OS, open **Integrations**, add a **Protect API** integration, copy its API key, and store it in HA secrets. An API key alone cannot create another API key.

Never put an API key in a dashboard URL, a public repository, or a card config.

## Camera audio playback

The HA camera proxy MJPEG endpoint is video-only. For doorbell audio in the browser, the camera entity needs HA stream support with WebRTC or HLS carrying audio.

If your camera stream has no audio track, the audio meter will stay at zero even though talkback may still work.

## Troubleshooting

- **Talkback failed: no audio encoder is available**  
  Ensure Home Assistant's `stream` integration is loaded, or set `ffmpeg_path` to an ffmpeg binary with `libopus`.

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
