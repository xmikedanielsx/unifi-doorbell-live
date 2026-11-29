# Automation

The integration should not own all notification behavior. Use a normal HA automation so users can choose their own notify targets, announcements, and conditions.

## Recommended action order

```text
1. camera.snapshot
2. doorbell_live.unifi_protect_doorbell
3. notify.mobile_app_...
4. music_assistant.play_announcement
```

## Example

```yaml
alias: UniFi Protect front doorbell
trigger:
  - platform: event
    event_type: event.received
    event_data:
      event_type: ring  # UniFi Protect native doorbell event value
condition: []
action:
  - action: camera.snapshot
    target:
      entity_id: camera.front_door
    data:
      filename: /config/www/doorbell.jpg

  - action: doorbell_live.unifi_protect_doorbell
    data:
      source: unifi_protect_doorbell

  - action: notify.mobile_app_example
    data:
      title: Someone is at the door
      message: Tap to open the live doorbell feed
      data:
        url: /unifi-doorbells?doorbell=1
        clickAction: /unifi-doorbells?doorbell=1
        actions:
          - action: URI
            title: Open Doorbell
            uri: /unifi-doorbells?doorbell=1

  - action: music_assistant.play_announcement
    target:
      entity_id: media_player.whole_house
    data:
      url: https://ha.example.com/local/doorbell-announcement.mp3
      announce_volume: 75
mode: single
```

## Notification URL rules

Use a relative URL for iOS/Android Companion Apps:

```yaml
url: /unifi-doorbells?doorbell=1
```

Use a full URL only when you intentionally want an external browser:

```yaml
url: https://ha.example.com/unifi-doorbells?doorbell=1
```

The `doorbell=1` flag opens the doorbell modal on the device that tapped the notification. It does not force any other client to open.

## Per-device auto-open

Set `auto_open_targets` in the integration config. Only those clients open when `doorbell_live_unifi_doorbell` fires.

The integration also applies `auto_open_return_seconds` to those auto-opens. If nobody touches the screen before that delay, the card closes the modal and returns to the previous page. The default is 30 seconds, and `0` disables the timer. Notification taps are not timed.

To override targets for one automation:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  targets:
    - kitchen-tablet
    - entry-tablet
```
