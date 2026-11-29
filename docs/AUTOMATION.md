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
      entity_id: camera.front_door_high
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
        url: /dashboard-doorbell?doorbell=1
        clickAction: /dashboard-doorbell?doorbell=1
        actions:
          - action: URI
            title: Open Doorbell
            uri: /dashboard-doorbell?doorbell=1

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
url: /dashboard-doorbell?doorbell=1
```

Use a full URL only when you intentionally want an external browser:

```yaml
url: https://ha.example.com/dashboard-doorbell?doorbell=1
```

The `doorbell=1` flag opens the doorbell modal on the device that tapped the notification. It does not force any other client to open.

## Per-device auto-open

Set `auto_open_targets` in the integration config. Only those clients open when `doorbell_live.unifi_protect_doorbell` fires.

To override targets for one automation:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  targets:
    - kitchen-tablet
    - entry-tablet
```
