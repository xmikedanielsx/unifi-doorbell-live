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

This keeps UniFi credentials and the RTP target inside Home Assistant.

## Requirements

- `talkback_enabled: true`
- UniFi console URL reachable from the HA host
- UniFi API key with Protect access
- UniFi camera ID
- `ffmpeg` with `libopus` available to Home Assistant
- HTTPS for browser microphone access
- admin HA user

## UniFi details

The integration calls:

```text
POST {console}/proxy/protect/integration/v1/cameras/{camera_id}/talkback-session
X-API-KEY: ...
```

UniFi returns an `rtp://...` target and sampling rate. The integration starts ffmpeg:

```text
PCM stdin -> libopus -> RTP target
```

## Camera audio playback

The HA camera proxy MJPEG endpoint is video-only. For doorbell audio in the browser, the camera entity needs HA stream support with WebRTC or HLS carrying audio.

If your camera stream has no audio track, the audio meter will stay at zero even though talkback may still work.

## Troubleshooting

- **Talkback failed: ffmpeg was not found**  
  Set `ffmpeg_path` in `/config/doorbell_live.yaml`.

- **Talkback requires an admin user**  
  Use an admin HA account, or delegate an admin-only dashboard.

- **Microphone permission failed**  
  Use HTTPS and allow mic access for the HA origin.

- **No audio from the doorbell**  
  Confirm the entity supports HA stream/WebRTC and that the source has audio.
