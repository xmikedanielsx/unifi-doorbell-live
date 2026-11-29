# Install Guide (HACS)

This guide installs **both** parts:

1. **Doorbell Live integration** — talks to Home Assistant and UniFi Protect.
2. **Doorbell Live card** — the live video/audio dashboard card.

Everything stays behind Home Assistant authentication. You do not publish a camera stream URL, and you do not put tokens in dashboard links.

This guide uses the dashboard path `doorbell-main`. Use the same path in the integration config, the dashboard, and the notification links.

---

## Before you start

You need:

- Home Assistant with **HACS** installed.
- An admin account in Home Assistant.
- A UniFi Protect doorbell camera exposed to Home Assistant.
- HTTPS for the browser that will use the microphone. Localhost is also allowed.

For the recommended **Simple mode**, also install and configure the standard **UniFi Protect** integration in Home Assistant first. Doorbell Live will reuse its console connection and API key.

For **Standalone mode**, you need your UniFi Protect console URL, camera ID, and API key. You provide those yourself; the HA UniFi Protect integration is not required.

---

## Step 1 — Add both repositories to HACS

1. In Home Assistant, open **HACS**.
2. Open the three-dot menu and choose **Custom repositories**.
3. Add the integration:
   - Repository: `xmikedanielsx/unifi-doorbell-live`
   - Category: **Integration**
4. Add the card:
   - Repository: `xmikedanielsx/unifi-doorbell-live-card`
   - Category: **Dashboard/Plugin** (some versions call this **Lovelace**)
5. Install both repositories.
6. Restart Home Assistant when prompted.
7. Reload your browser after the restart.

On newer versions, HACS may show **Settings → Marketplace** and **Add from link**. The same two repository URLs apply.

---

## Step 2 — Add the dashboard resource

HACS usually adds this automatically. Check it first:

1. Go to **Settings → Dashboards → Resources**.
2. Look for `doorbell-live-card.js`.

If it is missing, add it:

1. Click **Add resource**.
2. URL:

   ```text
   /hacsfiles/unifi-doorbell-live-card/doorbell-live-card.js
   ```

3. Resource type: **JavaScript module**.

Some installs use this path instead:

```text
/local/community/unifi-doorbell-live-card/doorbell-live-card.js
```

Use whichever path exists on your system. Do not add both.

---

## Step 3 — Choose a setup method

You can set up Doorbell Live in the UI or with a YAML file.

- **UI setup** is easiest for Simple mode.
- **YAML setup** is easiest for Standalone mode because secrets are simple to use.

You only need to do one of these.

---

## Option A — Simple mode in the UI (recommended)

Use this if you already have the Home Assistant UniFi Protect integration configured.

1. Go to **Settings → Devices & services → Add integration**.
2. Search for **Doorbell Live** and select it.
3. Choose **Discover doorbells**.
4. Select the doorbell camera entities to add. Each one becomes its own hub.
5. Fill in the shared settings:
   - **Name**: a base name such as `Front Door`
   - **URL mode**: `auto` is fine for most installs
   - **UniFi connection mode**: `simple`
   - **Dashboard path**: `/doorbell-main`
   - **External base URL**: your public Home Assistant URL, for example `https://ha.example.com`
   - **Talkback enabled**: on
   - **Auto-open targets**: add the IDs you will use in Step 4, or add them after Step 4
   - **Auto-open return delay (seconds)**: `30` is a good default. Set `0` to disable the automatic timeout; closing the modal still returns to the previous page.
   - **Default muted**: on
6. Optional: upload an MP3 for **Target sound** and/or **Speaker alerts**. See Step 7.
7. Submit.

Simple mode discovers the UniFi camera ID from each camera entity registry entry. You do not need to paste a console URL or API key into the card.

If discovery finds nothing, choose **Set up manually** instead and fill in the same fields plus **Camera entity**.

---

## Option B — YAML setup (Simple or Standalone)

### 3.1 Add the YAML marker

Add this line to `configuration.yaml`:

```yaml
doorbell_live:
```

This tells Home Assistant to load the integration at startup.

### 3.2 Create the config file

Create `/config/doorbell_live.yaml`.

#### Simple mode example (recommended)

```yaml
name: Front Door
mode: auto
unifi_mode: simple
camera_entity: camera.front_door
dashboard_path: /doorbell-main
external_base_url: https://ha.example.com
talkback_enabled: true
default_muted: true

auto_open_targets:
  - doorbell-browser
auto_open_return_seconds: 30
```

#### Standalone mode example

Use this only if you are not using the HA UniFi Protect integration.

```yaml
name: Front Door
mode: auto
unifi_mode: standalone
camera_entity: camera.front_door
dashboard_path: /doorbell-main
external_base_url: https://ha.example.com
talkback_enabled: true
default_muted: true

unifi_console_url: !secret unifi_console_url
unifi_camera_id: !secret unifi_camera_id
unifi_api_key_secret: unifi_protect_api
verify_ssl: false

auto_open_targets:
  - doorbell-browser
auto_open_return_seconds: 30
```

Then add these to `/config/secrets.yaml`:

```yaml
unifi_console_url: https://unifi.example.com
unifi_camera_id: your-camera-id-here
unifi_protect_api: your-api-key-here
```

Never put the API key directly in the dashboard or in a notification link.

### 3.3 Restart Home Assistant

Restart Home Assistant. The YAML file is imported as a config entry only when no entry exists yet.

After the first import, edit the config entry in the UI. If you want YAML to be imported again, delete the config entry and restart.

---

## Step 4 — Create the dashboard

1. Go to **Settings → Dashboards → Add dashboard**.
2. Create a dashboard with URL path:

   ```text
   doorbell-main
   ```

3. Open the dashboard, enter edit mode, and add a card with this YAML:

```yaml
type: custom:doorbell-live-card
camera_entity: camera.front_door
title: Front Door
target_id: DEVICE_ID_FROM_STEP_5
target_name: Main doorbell browser
default_muted: true
# Optional per-device override; 0 disables the timeout, close still returns.
auto_open_return_seconds: 30
```

Use the same `camera_entity` you used in the integration config.

`target_id` must be the device ID you copied in Step 5. Use the ID of the tablet or phone that loads this dashboard.

If you created several doorbells with discovery, add the hub's `entry_id` so this card only reacts to its own doorbell:

```yaml
type: custom:doorbell-live-card
entry_id: your-entry-id-here
camera_entity: camera.front_door
title: Front Door
target_id: DEVICE_ID_FROM_STEP_5
default_muted: true
auto_open_return_seconds: 30
```

To find entry IDs, call `doorbell_live.list_doorbells` in **Developer Tools → Actions**.

---

## Step 5 — Add auto-open targets (only needed for auto-open)

Use the Home Assistant **device ID** for each tablet or phone. The card and the integration must contain the same ID. A device ID by itself does not open the modal; the card must report that ID, which is why Step 5 and the card's `target_id` must match.

Find the device ID in Home Assistant:

1. Go to **Settings → Devices & services → Devices**.
2. Search for the device, for example `home_ipad`.
3. Click the device. The URL becomes `/config/devices/device/<device-id>`.
4. Copy the 32-character hex ID after the last `/`. For example: `0123456789abcdef0123456789abcdef`.
5. Alternative: open **Settings → Devices & services → Entities**, search `device_tracker.home_ipad`, click the entity, then click its **Device** link and copy the ID from the URL.

Then:

1. Add that ID to **Auto-open targets** in the integration options (comma-separated or one per line), or to `auto_open_targets` in YAML.
2. Set `target_id: <that same device ID>` in the card on that device, as shown in Step 4.
3. Open the doorbell dashboard once on that device so the card registers the ID. Optional: call `doorbell_live.list_clients` in **Developer Tools → Actions** to confirm it appears.
4. Choose the **Auto-open return delay** in the integration options, or `auto_open_return_seconds` in YAML. The default is 30 seconds; `0` disables the automatic timeout.

When an allowlisted device auto-opens and nobody touches the screen before the delay expires, the card closes the modal and returns to the page that was open before the doorbell event. Any tap, key press, or scroll keeps the modal open, but closing it still returns to that previous page. A notification tap still opens the dashboard on the device that tapped it and is not timed.

### Push from another dashboard

A card can only auto-open from an event when its dashboard is loaded. Create one hidden helper dashboard named **UniFi Doorbells** with URL path `/unifi-doorbells` and `show_in_sidebar: false`, and put one card there for each doorbell. This is the only dashboard auto targets require; adding cards to personal dashboards is optional.

If a tablet normally sits on a different dashboard, install Browser Mod and register that browser once. In current Browser Mod versions the **Register** switch in `/browser-mod` is admin-only. If the tablet signs in with a non-admin user, open the Browser Mod integration settings as an admin, turn on **Auto-register**, reload the tablet's browser once, then turn Auto-register off again. Alternatively, temporarily sign in as admin on the tablet, enable **Register**, and sign back in with the normal user. Use a Browser Mod automation on `doorbell_live_unifi_doorbell` to navigate the registered browser to `/unifi-doorbells/live?doorbell=1&auto_return=1`. The card README has the full automation YAML. The no-interaction timeout returns the browser to the dashboard it came from, so the tablet does not have to stay on the doorbell page.

Home Assistant only lets admin users subscribe to custom events. A non-admin tablet cannot auto-open directly from a card sitting on its current dashboard, but this Browser Mod URL push still works because the URL arguments open the matching card's modal without an event subscription.


---

## Step 6 — Set up sounds

Each doorbell hub has two independent sound settings. Open **Settings → Devices & services → Doorbell Live → Configure** for the hub.

### Target sound

1. Turn on **Play a sound on allowlisted browser targets**.
2. Click **Upload target sound MP3** and choose an `.mp3` file.
3. Set **Target sound volume**.
4. Save.

When the doorbell event matches an allowlisted browser, that card opens and plays the uploaded MP3. For a Browser Mod push to a hidden dashboard, the automation URL carries `event_id`, `target_sound_url`, and `target_sound_volume` so the sound also plays after the new page loads. Browsers may require one prior tap or click on the dashboard before they allow unmuted audio; the card retries on the first interaction. This is a browser rule, not a Doorbell Live setting.

### Speaker alerts

1. Turn on **Play an alert on HA speakers**.
2. Select one or more **Alert speakers** from the HA `media_player` entities.
3. Click **Upload alert sound MP3** and choose an `.mp3` file.
4. Set **Alert speaker volume**.
5. Save.

For Music Assistant players, Home Assistant calls `music_assistant.play_announcement`. The current song, its position, and the original music volume are restored after the alert. For other speakers, Doorbell Live requests announcement playback with `media_player.play_media`; if that player has no announcement support, it falls back to `media_player.volume_set` followed by `media_player.play_media`. Some speaker integrations need an absolute URL; fill in **External base URL** so the relative `/local/...` URL can be expanded.

Uploaded MP3s are copied to `/config/www/doorbell_live` and served from `/local/doorbell_live`. They are static files, not camera streams, and are not secret. Do not put sensitive audio in them.

You can turn either sound path on or off with the **Doorbell target sound** and **Doorbell speaker alerts** switch entities in Home Assistant.

---

## Step 7 — Turn on built-in notifications

The doorbell action sends the notification itself. The `targets` field in that action is **only** for auto-open and never controls notifications.

1. Go to **Settings → Devices & services → Doorbell Live → Configure**.
2. Fill in the notification section:
   - **Enable built-in doorbell notification**: leave this off until you have chosen a service.
   - **Notify services**: enter your Home Assistant notify service(s), one per line, for example `mobile_app_your_phone`. `notify.mobile_app_your_phone` also works.
   - **Notification title**: defaults to `Someone is at the door`. Change it if you want.
   - **Notification message**: defaults to `Tap to open the live doorbell feed`. Change it if you want.
   - **Notification icon**: defaults to `mdi:doorbell-video` so the alert is recognizable as a doorbell.
   - **Notification tag**: defaults to `doorbell_live`. Repeat presses replace the previous alert on most phones.
   - **Notification channel**: defaults to `Doorbell`. On Android you can change its sound and importance in the phone's notification settings after the first alert.
   - **Icon color / background color**: optional. Defaults are a white icon on Home Assistant blue.
3. Save. The integration reloads.
4. Go to **Settings → Entities**, search for **Doorbell notifications**, and turn the switch on. You can also add that switch to a dashboard and toggle it there.

The deep link is added automatically: `/doorbell-main?doorbell=1`. Use the same dashboard path from Step 4. Do not add a token or API key to the link.

The icon uses the Companion App's notification icon field. On iOS, keep the title filled in and use a recent Companion App for the custom doorbell icon to appear.

To control who gets which notifications, choose different HA notify services and use your Companion App's notification channel settings. Turning the switch off stops the built-in notification but does not change auto-open or sounds.

---

## Step 8 — Use the doorbell action

For one doorbell, call this from your UniFi Protect ring automation:

```yaml
action: doorbell_live.unifi_protect_doorbell
```

For multiple doorbells, target the correct hub with either `camera_entity` or `entry_id`:

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  camera_entity: camera.front_door
```

```yaml
action: doorbell_live.unifi_protect_doorbell
data:
  entry_id: your-entry-id-here
```

The action fires the HA event first, then sends the configured notification and speaker alert. `targets` only overrides auto-open; it never changes notification recipients or speakers.

---

## Step 9 — Test it

1. Open the dashboard. You should see a muted live preview.
2. Tap the preview. The modal opens with audio on and the mic off.
3. The speaker button has a thin ring that fills green with doorbell audio.
4. Tap the mic button to start talkback. The browser asks for microphone permission, and the mic ring follows your voice.
5. Move the mouse or tap the video to show the fading controls.
6. In **Developer Tools → Actions**, call `doorbell_live.unifi_protect_doorbell`. The configured notification should arrive; tap it and the modal should open.
7. If sounds are enabled, the allowlisted browser should play the target MP3 and the selected speakers should play the alert MP3.
8. On an allowlisted tablet, call the action again and do not touch the screen. After the configured auto-open return delay, the modal should close and return to the previous page. Repeat once and tap the video or a control; the modal should stay open.
9. Turn the **Doorbell notifications**, **Doorbell target sound**, and **Doorbell speaker alerts** switches off one at a time and call the action again. Each disabled feature should stop while auto-open stays unchanged.
