# Install

## Home Assistant 2026.11+

HACS is now built into Home Assistant as **Settings -> Marketplace**.

1. Open **Settings -> Marketplace**.
2. In the upper-right corner, select **Add from link**.
3. Under **GitHub link**, enter `https://github.com/xmikedanielsx/unifi-doorbell-live` or `xmikedanielsx/unifi-doorbell-live`.
4. Select **Add**. If Marketplace asks for a type, choose **Integration**.
5. Connect GitHub with the device code if prompted.
6. Open the repository page and select **Install**.
7. Restart Home Assistant if prompted.

This repository contains the integration. The Lovelace card is a separate Marketplace repository: `xmikedanielsx/unifi-doorbell-live-card`. Add it the same way and choose **Dashboard**/**Plugin** if Marketplace asks for a type.

## Older Home Assistant with HACS

1. In HACS, add `xmikedanielsx/unifi-doorbell-live` as a custom **Integration** repository.
2. Add `xmikedanielsx/unifi-doorbell-live-card` as a custom **Dashboard** repository.
3. Install both repositories.
4. Restart Home Assistant if prompted.

## Manual install

Copy the folders:

```text
custom_components/doorbell_live/  -> /config/custom_components/doorbell_live/
www/community/doorbell-live/      -> /config/www/community/doorbell-live/
```

Restart Home Assistant.

## Add the card resource

In **Settings -> Dashboards -> Resources**, add:

```text
/local/community/unifi-doorbell-live-card/doorbell-live-card.js
```

Type: `JavaScript module`.

Older HACS installs may also use:

```text
/hacsfiles/doorbell-live/doorbell-live-card.js
```

## Configure

Either:

- use **Settings -> Devices & services -> Add integration -> Doorbell Live**, or
- copy `sample/doorbell_live.yaml` to `/config/doorbell_live.yaml` and edit it.

The YAML file is imported on Home Assistant startup.

## Add the dashboard

Create a dashboard with URL path:

```text
dashboard-doorbell
```

Paste `dashboards/doorbell.yaml` into it.

The card config must use the same camera entity you configured in the integration.
