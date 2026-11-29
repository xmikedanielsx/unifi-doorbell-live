# Automation

The integration should not own all notification behavior. Use a normal HA automation so users can choose their own notify targets, announcements, and conditions.

## Recommended action order

```text
1. camera.snapshot
2. doorbell_live.ring
3. notify.mobile_app_...
4. music_assistant.play_announcement
```

## Example

```yaml
alias: Front doorbell ring
trigger:
  - platform: event
    event_type: event.received
    event_data:
      event_type: ring
condition: []
action:
  - action: camera.snapshot
    target:
      entity_id: camera.front_door_high
    data:
      filename: /config/www/doorbell.jpg

  - action: doorbell_live.ring
    data:
      source: front_door_ring

  - action: notify.mobile_app_example
    data:
      title: Someone is at the door
      message: Tap to open the live doorbell feed
      data:
        url: /dashboard-doorbell?ring=1
        clickAction: /dashboard-doorbell?ring=1
        actions:
          - action: URI
            title: Open Doorbell
            uri: /dashboard-doorbell?ring=1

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
url: /dashboard-doorbell?ring=1
```

Use a full URL only when you intentionally want an external browser:

```yaml
url: https://ha.example.com/dashboard-doorbell?ring=1
```

The `ring=1` flag opens the doorbell modal on the device that tapped the notification. It does not force any other client to open.

## Per-device auto-open

Set `auto_open_targets` in the integration config. Only those clients open when `doorbell_live.ring` fires.

To override targets for one automation:

```yaml
action: doorbell_live.ring
data:
  targets:
    - kitchen-tablet
    - entry-tablet
```
