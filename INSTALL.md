# Install Guide (HACS / Marketplace) — from scratch

This guide installs both parts of the project:

1. **Doorbell Live integration** — talks to Home Assistant and UniFi Protect.
2. **Doorbell Live card** — the live video/audio dashboard card.

It also installs **Browser Mod**, which is required for no-tap push from any dashboard. Everything stays behind Home Assistant authentication. You never publish a camera stream URL, and you never put a token in a dashboard link.

New installs use one hidden helper dashboard with URL path `/unifi-doorbells`. Adding the card to your own dashboards is optional.

> **Install method:** Both parts install through **HACS**. On newer Home Assistant versions the same interface appears as **Settings → Marketplace** with **Add from link**; older versions use **HACS → Custom repositories**. Either path installs the same repositories, and Step 1 shows both.

> **How to read this guide**
>
> - **USER ACTION** means you must do it in Home Assistant, HACS/Marketplace, or on the tablet/phone. It cannot be done from the server side.
> - **EXPECTED RESULT** tells you what you should see before moving on.
>
> Generic examples in this guide (`camera.front_door`, `0123456789abcdef0123456789abcdef`, `https://ha.example.com`) are placeholders. Replace them with your own values. Never paste a real API key, token, or internal URL into public docs or issues.

---

## Before you start

You need:

- Home Assistant with **HACS** available (shown as **Settings → Marketplace** on newer versions).
- An admin account in Home Assistant.
- A UniFi Protect doorbell camera exposed to Home Assistant.
- **HTTPS** for the browser that will use the microphone. Localhost is also allowed. Plain HTTP (for example a direct internal IP) disables microphone and speaker selection.
- The **UniFi Protect** Home Assistant integration configured if you want **Simple mode**.

Choose one setup mode now:

- **Simple mode (recommended):** Doorbell Live reuses the camera and API key from the Home Assistant UniFi Protect integration.
- **Standalone mode:** Doorbell Live uses a console URL, camera ID, and API key that you provide in `secrets.yaml`. The HA UniFi Protect integration is not required.

---

## Step 1 — Add the repositories (HACS / Marketplace)

**USER ACTION**

Use the flow that matches your Home Assistant version:

- **New Marketplace UI:** go to **Settings → Marketplace** and use **Add from link**.
- **Older HACS UI:** open **HACS** and use the three-dot menu → **Custom repositories**.

Add both repositories:

| Repository URL | Category |
| --- | --- |
| [https://github.com/xmikedanielsx/unifi-doorbell-live](https://github.com/xmikedanielsx/unifi-doorbell-live) | **Integration** |
| [https://github.com/xmikedanielsx/unifi-doorbell-live-card](https://github.com/xmikedanielsx/unifi-doorbell-live-card) | **Dashboard/Plugin** (called **Lovelace** in some versions) |

For each repository:

1. Open the repository link in the table and copy its URL, then paste it into **Add from link** (or **Custom repositories**) and choose the category from the table above.
2. Add it, then find it in the list and click **Install** / **Download**.

Then:

1. Install **Browser Mod** from the default store (search for **Browser Mod**). If it is not listed, add [https://github.com/thomasloven/hass-browser_mod](https://github.com/thomasloven/hass-browser_mod) as an **Integration** repository the same way and install it.
2. Restart Home Assistant when prompted.
3. Reload the browser after the restart.

Browser Mod is only used for browser registration and navigation. Leave its **enable camera entity** and **enable go2rtc using WHIP** options **off**; this card uses the Home Assistant camera stream directly.

**EXPECTED RESULT:** The Marketplace/HACS list shows all three repositories as installed. No `doorbell_live` errors appear in **Settings → System → Logs**.

---

## Step 2 — Verify the card resource

Marketplace/HACS normally adds the card resource automatically.

**USER ACTION**

1. Go to **Settings → Dashboards → Resources**.
2. Look for a JavaScript module whose URL ends in `doorbell-live-card.js`.

If it is missing:

1. Click **Add resource**.
2. Use the URL that exists on your system:

   ```text
   /hacsfiles/unifi-doorbell-live-card/doorbell-live-card.js
   ```

   or:

   ```text
   /local/community/unifi-doorbell-live-card/doorbell-live-card.js
   ```

3. Set resource type to **JavaScript module**.
4. Add only one of those URLs, not both.

**EXPECTED RESULT:** The resource appears in the list and is enabled.

---

## Step 3 — Find the Home Assistant device ID of the target

This is the Home Assistant **device ID**, not the Browser Mod browser ID. It is used for auto-open only.

**USER ACTION**

1. Go to **Settings → Devices & services → Devices**.
2. Search for the tablet or phone, for example `home_ipad`.
3. Click the device. The URL becomes `/config/devices/device/<device-id>`.
4. Copy the hex ID after the last `/`. Example format: `0123456789abcdef0123456789abcdef`.
5. Save it somewhere safe. You will use it in the integration config and in the card.

Alternative: **Settings → Devices & services → Entities** → search `device_tracker.home_ipad` → click its **Device** link → copy the ID from the URL.

**EXPECTED RESULT:** You have one 32-character hex device ID for each device that should auto-open.

---

## Step 4 — Configure the integration

Do **one** of the following: Option A or Option B.

### Option A — Simple mode in the UI (recommended)

Use this if the Home Assistant UniFi Protect integration is already configured.

**USER ACTION**

1. Go to **Settings → Devices & services → Add integration**.
2. Search for **Doorbell Live** and select it.
3. Choose **Discover doorbells**.
4. Select the doorbell camera entities to add. Each doorbell becomes its own hub.
5. Fill in the shared settings:
   - **Name**: a base name such as `Front Door`
   - **URL mode**: `auto`
   - **UniFi connection mode**: `simple`
   - **Dashboard path**: `/unifi-doorbells`
   - **External base URL**: your public HTTPS Home Assistant URL, for example `https://ha.example.com`
   - **Talkback enabled**: on
   - **Auto-open targets**: paste the device IDs from Step 3, one per line
   - **Auto-open return delay (seconds)**: `30` (use `0` to disable only the automatic timeout)
   - **Default muted**: on
6. Leave the sound settings for now; you will return to them in Step 8.
7. Submit.

If discovery finds nothing, choose **Set up manually** and fill in the same fields plus **Camera entity**.

### Option B — YAML setup (Simple or Standalone)

**USER ACTION**

1. Add this to `configuration.yaml`:

   ```yaml
   doorbell_live:
   ```

2. Create `/config/doorbell_live.yaml`.

   Simple mode example:

   ```yaml
   name: Front Door
   mode: auto
   unifi_mode: simple
   camera_entity: camera.front_door
   dashboard_path: /unifi-doorbells
   external_base_url: https://ha.example.com
   talkback_enabled: true
   default_muted: true

   auto_open_targets:
     - 0123456789abcdef0123456789abcdef
   auto_open_return_seconds: 30
   ```

   Standalone mode example:

   ```yaml
   name: Front Door
   mode: auto
   unifi_mode: standalone
   camera_entity: camera.front_door
   dashboard_path: /unifi-doorbells
   external_base_url: https://ha.example.com
   talkback_enabled: true
   default_muted: true

   unifi_console_url: !secret unifi_console_url
   unifi_camera_id: !secret unifi_camera_id
   unifi_api_key_secret: unifi_protect_api
   verify_ssl: false

   auto_open_targets:
     - 0123456789abcdef0123456789abcdef
   auto_open_return_seconds: 30
   ```

3. For Standalone mode, add to `/config/secrets.yaml`:

   ```yaml
   unifi_console_url: https://unifi.example.com
   unifi_camera_id: your-camera-id-here
   unifi_protect_api: your-api-key-here
   ```

4. Restart Home Assistant. The YAML file is imported only when no config entry exists yet. After the first import, edit the config entry in the UI.

**EXPECTED RESULT:** One **Doorbell Live** config entry exists per doorbell. Calling `doorbell_live.list_doorbells` in **Developer Tools → Actions** shows the entry IDs.

---

## Step 5 — Create the hidden helper dashboard

This is the only dashboard auto-open requires.

**USER ACTION**

1. Go to **Settings → Dashboards → Add dashboard**.
2. Set:
   - **Title**: `UniFi Doorbells`
   - **URL path**: `unifi-doorbells`
   - **Show in sidebar**: off
3. Open the dashboard, enter edit mode, and add a card with this YAML:

   ```yaml
   type: custom:doorbell-live-card
   camera_entity: camera.front_door
   title: Front Door
   target_id: 0123456789abcdef0123456789abcdef
   default_muted: true
   auto_open_return_seconds: 30
   ```

4. Use the same `camera_entity` and device ID from Steps 3 and 4.
5. If you have several doorbells, add the hub's `entry_id` so only its card reacts:

   ```yaml
   type: custom:doorbell-live-card
   entry_id: your-entry-id-here
   camera_entity: camera.front_door
   title: Front Door
   target_id: 0123456789abcdef0123456789abcdef
   default_muted: true
   ```

6. Save the dashboard.

You may also add the same card to your own dashboards if you want a manual preview there. That is optional.

**EXPECTED RESULT:** Opening `https://<your HA>/unifi-doorbells` shows a muted live preview. The dashboard is not in the sidebar.

---

## Step 6 — Register the target browser in Browser Mod

**USER ACTION — this must be done on the target device**

1. On the tablet, open `https://<your HA>/browser-mod` while signed in as an admin.
2. Turn **Register** on for this browser.
3. If the tablet uses a non-admin account, do this instead:
   1. As an admin, open the Browser Mod integration settings and turn on **Auto-register**.
   2. Reload the tablet's browser once.
   3. Turn **Auto-register** off again.
4. In Home Assistant, go to **Settings → Devices & services → Browser Mod** and confirm the tablet's browser is listed.
5. Click that Browser Mod device and copy the device ID from the URL. You will use it in Step 7.

Keep Browser Mod's camera entity and go2rtc/WHIP options off.

**EXPECTED RESULT:** The tablet's browser appears under Browser Mod, with a device ID you can copy.

---

## Step 7 — Create the Browser Mod push automation

This automation navigates a registered browser from any dashboard to the hidden doorbell dashboard when a ring arrives. It uses the real event the integration fires.

**USER ACTION**

Create a UI automation with this YAML:

```yaml
alias: Doorbell - push to auto dashboard
trigger:
  - platform: event
    event_type: doorbell_live_unifi_doorbell
condition: []
action:
  - action: browser_mod.navigate
    data:
      browser_id:
        - YOUR_BROWSER_MOD_DEVICE_ID
      path: >-
        /unifi-doorbells/live?doorbell=1&auto_return=1&entry_id={{ trigger.event.data.entry_id }}&camera_entity={{ trigger.event.data.camera_entity | urlencode }}&event_id={{ trigger.event.data.event_id }}&target_sound_url={{ trigger.event.data.target_sound_url | urlencode }}&target_sound_volume={{ trigger.event.data.target_sound_volume }}
```

Replace `YOUR_BROWSER_MOD_DEVICE_ID` with the ID from Step 6. To push several browsers, add more IDs under `browser_id`.

What the URL arguments do:

- `doorbell=1` opens the matching card's modal on arrival. `?ring=1` is a compatibility alias.
- `auto_return=1` makes this a timed push. With no tap, key press, or scroll for `auto_open_return_seconds`, the modal closes and returns to the previous dashboard.
- `entry_id` and `camera_entity` select the correct card when the hidden dashboard has several doorbells.
- `event_id`, `target_sound_url`, and `target_sound_volume` carry the uploaded **target sound** to a browser that was on another dashboard.

Home Assistant only allows admin users to subscribe to custom events. A non-admin browser cannot auto-open directly from a card on its current dashboard, but this Browser Mod URL push still works because the URL arguments open the modal without an event subscription.

**EXPECTED RESULT:** The automation is saved and enabled. Triggering it navigates the target browser to `/unifi-doorbells/live`.

---

## Step 8 — Set up the two separate sounds

These are independent. You can enable either, both, or neither.

**USER ACTION**

Open **Settings → Devices & services → Doorbell Live → Configure** for the hub.

### Target sound — plays in the browser

1. Turn on **Play a sound on allowlisted browser targets**.
2. Click **Upload target sound MP3** and choose an `.mp3` file.
3. Set **Target sound volume**.
4. Save.

This sound is only for allowlisted browser targets. Keep the device ID from Step 3 in **Auto-open targets** so the integration includes the sound for that target. iOS may hold the sound until the first tap or click; the card retries on the first interaction.

### Speaker alert — plays on Home Assistant speakers

1. Turn on **Play an alert on HA speakers**.
2. Select one or more **Alert speakers** from the HA `media_player` entities.
3. Click **Upload alert sound MP3** and choose an `.mp3` file.
4. Set **Alert speaker volume**.
5. Save.

For Music Assistant players, Home Assistant calls `music_assistant.play_announcement` and restores the previous track and volume. For other speakers, Doorbell Live uses `media_player.play_media`, with a volume fallback if announcements are unsupported. Fill in **External base URL** if your speaker integration needs an absolute URL.

Uploaded MP3s are copied to `/config/www/doorbell_live` and served from `/local/doorbell_live`. They are static files, not camera streams.

**EXPECTED RESULT:** **Doorbell target sound** and **Doorbell speaker alerts** switch entities exist and reflect your choices.

---

## Step 9 — Turn on built-in notifications

The built-in notification sends a tap-to-open link automatically. The `targets` field on the doorbell action is **only** for auto-open; it never changes who receives a notification.

**USER ACTION**

1. Open **Settings → Devices & services → Doorbell Live → Configure**.
2. Fill in:
   - **Notify services**: one per line, for example `mobile_app_your_phone`
   - **Notification title**: defaults to `Someone is at the door`
   - **Notification message**: defaults to `Tap to open the live doorbell feed`
   - **Notification icon**: defaults to `mdi:doorbell-video`
   - **Notification tag**: defaults to `doorbell_live`
   - **Notification channel**: defaults to `Doorbell`
3. Save. The integration reloads.
4. Go to **Settings → Entities**, search **Doorbell notifications**, and turn the switch on.

The deep link added automatically is `/unifi-doorbells?doorbell=1`. `?ring=1` is accepted as a compatibility alias. Do not add a token or API key to the link.

**EXPECTED RESULT:** Tapping a notification opens the hidden dashboard with the doorbell modal. A notification tap is not timed.

---

## Step 10 — Connect the UniFi Protect ring automation

The integration does not listen for UniFi Protect rings by itself. Create a normal HA automation that fires when the doorbell event is received, then call the integration action. This keeps notify targets and conditions under your control.

**USER ACTION**

1. Go to **Settings → Automations & scenes**, create a new automation, and choose **Edit in YAML**.
2. Paste this, replacing the event entity if your doorbell uses a different one:

   ```yaml
   alias: Doorbell Live - UniFi Protect ring
   trigger:
     - trigger: event.received
       target:
         entity_id: event.front_door_doorbell
       options:
         event_type:
           - ring
   condition: []
   action:
     - action: doorbell_live.unifi_protect_doorbell
   mode: single
   ```

3. Save it and leave it enabled.

For multiple doorbells, select the hub in the action with `data: entry_id: your-entry-id-here` or `data: camera_entity: camera.front_door`. The action fires `doorbell_live_unifi_doorbell` first, then sends the configured notification and speaker alert. Do not put `targets` in this automation; auto-open targets come from the integration options.

**EXPECTED RESULT:** Pressing the physical doorbell calls the action, fires the event, shows the notification, and opens the registered browser.

---

## Step 11 — Test from a clean install

**USER ACTION**

1. Open `https://<your HA>/unifi-doorbells`. A muted live preview should appear.
2. Tap the preview. The modal opens with audio on and the mic off.
3. Tap the mic button to start talkback. This only works over HTTPS.
4. In **Developer Tools → Actions**, call `doorbell_live.unifi_protect_doorbell`. The notification should arrive; tap it and the modal should open.
5. Press the physical doorbell while the iPad is on another dashboard. Browser Mod should navigate it to `/unifi-doorbells/live` and open the modal.
6. If the target sound is enabled, tap the iPad once if iOS delays audio; the uploaded MP3 should then play. The speaker alert should play on the selected HA speakers independently.
7. Leave an auto-opened modal untouched. After `auto_open_return_seconds`, it should close and return to the previous dashboard. Repeat and tap the video; the modal should stay open. Closing it by hand should still return to the previous dashboard.
8. Set `auto_open_return_seconds` to `0`, repeat the push, and confirm the modal stays open until you close it, still returning to the previous dashboard.
9. Turn **Doorbell notifications**, **Doorbell target sound**, and **Doorbell speaker alerts** off one at a time and call the action again. Each feature should stop while auto-open remains unchanged.

**EXPECTED RESULT:** All of the above pass before you upgrade Home Assistant or publish a guide.

---

## Uninstall / clean removal

Use this to strip this project from a Home Assistant install, for example before a from-scratch test. Do not delete unrelated automations, dashboards, or files.

**USER ACTION**

1. **Delete automations** that call `doorbell_live.unifi_protect_doorbell` or navigate a browser with `/unifi-doorbells/live?doorbell=1`.
2. **Delete the hidden dashboard** named **UniFi Doorbells** (`/unifi-doorbells`) under **Settings → Dashboards**.
3. **Delete the card resource** `doorbell-live-card.js` under **Settings → Dashboards → Resources**.
4. **Delete every Doorbell Live config entry** under **Settings → Devices & services → Doorbell Live → Delete**.
5. **Remove YAML configuration** if you used Option B:
   - Delete `/config/doorbell_live.yaml`.
   - Remove the `doorbell_live:` marker from `configuration.yaml` if you added it.
   - If either file remains, the next restart silently re-imports the old settings and blocks a fresh UI setup.
6. **Remove uploaded sounds** by deleting `/config/www/doorbell_live` with File Editor, Studio Code Server, or the Terminal add-on. HACS does not remove this folder.
7. **Remove any diagnostic helpers** you created during testing under **Settings → Devices & services → Helpers**. Removing only the entity registry entry is not enough; delete the helper itself.
8. **Uninstall both repositories**:
   - Uninstall **UniFi Protect Doorbell Live** and **UniFi Protect Doorbell Live Card**.
   - Remove their entries from **Settings → Marketplace → Add from link** or HACS **Custom repositories**, depending on your UI.
9. **Deregister Browser Mod browsers** that were registered for this project:
   - If **Auto-register** is on, turn it off first, or active browsers will be recreated.
   - In the Browser Mod panel, unregister the target browser, or call:

     ```yaml
     action: browser_mod.deregister_browser
     data:
       browser_id:
         - YOUR_BROWSER_MOD_DEVICE_ID
     ```

   - Confirm no Browser Mod devices for those browsers remain under **Settings → Devices & services → Browser Mod**.
10. **Restart Home Assistant**. This clears in-memory services and restored states.
11. Optional: remove `/config/www/doorbell.jpg` only if no other automation writes or uses it.

**EXPECTED RESULT:** No `doorbell_live` config entries, services, dashboards, resources, automations, helpers, Marketplace/HACS repositories, YAML config file/marker, uploaded sound folder, or Browser Mod devices for this project remain.
