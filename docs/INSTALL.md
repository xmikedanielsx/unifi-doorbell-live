# Install

## HACS custom repositories

This integration is installed through HACS as a custom repository.

1. In HACS, open **Integrations**.
2. Use the three-dot menu and choose **Custom repositories**.
3. Add `xmikedanielsx/unifi-doorbell-live` with category **Integration**.
4. Open **Frontend** (or **Dashboard**) and add `xmikedanielsx/unifi-doorbell-live-card` with category **Dashboard/Plugin**.
5. Install both repositories.
6. Restart Home Assistant if prompted.

Newer Home Assistant versions may call HACS **Settings -> Marketplace** and offer **Add from link**. The same two repository URLs apply.

## Manual install

Copy the folders:

```text
custom_components/doorbell_live/  -> /config/custom_components/doorbell_live/
```

The card lives in the separate repository `xmikedanielsx/unifi-doorbell-live-card`. Copy its JavaScript file into `/config/www/community/unifi-doorbell-live-card/`.

Restart Home Assistant.

## Add the card resource

In **Settings -> Dashboards -> Resources**, add:

```text
/local/community/unifi-doorbell-live-card/doorbell-live-card.js
```

Type: `JavaScript module`.

Older HACS installs may also use:

```text
/hacsfiles/unifi-doorbell-live-card/doorbell-live-card.js
```

## Configure

Either:

- use **Settings -> Devices & services -> Add integration -> Doorbell Live**, or
- add `doorbell_live:` to `configuration.yaml`, copy `sample/doorbell_live.yaml` to `/config/doorbell_live.yaml`, and edit it.

The `doorbell_live:` marker is required so Home Assistant loads the integration at startup. The YAML file is imported as a config entry only if no entry already exists. After that first import, YAML changes do not update the entry; use the UI or delete the entry and restart to re-import.

The default `unifi_mode` is `simple`, which reuses your existing Home Assistant UniFi Protect integration. Choose `standalone` only if you want to supply the console URL, camera ID, and API key yourself.

If you already have a Doorbell Live config entry created by an older release, edit it in the UI and set **UniFi connection mode** to **Simple**, or delete the config entry so the updated YAML file is imported again.

## Add the dashboard

Create a dashboard with URL path:

```text
dashboard-doorbell
```

Paste `dashboards/doorbell.yaml` into it.

The card config must use the same camera entity you configured in the integration.
