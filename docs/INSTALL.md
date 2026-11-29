# Install

## Home Assistant 2026.11+

HACS is now built into Home Assistant as **Settings -> Marketplace**.

1. Open **Settings -> Marketplace**.
2. Add this repository as a custom repository if it is not in the public catalog.
3. Install **Doorbell Live**.
4. Restart Home Assistant if prompted.

## Older Home Assistant with HACS

1. In HACS, add this repository as a custom **Integration** repository.
2. Install **Doorbell Live**.
3. Restart Home Assistant.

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
/local/community/doorbell-live/doorbell-live-card.js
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
