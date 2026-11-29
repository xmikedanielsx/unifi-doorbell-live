# Reverse proxy

Use your normal HA reverse proxy. Do not expose extra ports.

## Required behavior

The proxy must support:

- normal HTTP through port 443,
- WebSocket upgrades for `/api/websocket`,
- long-lived streaming responses if you use camera streams through HA,
- secure headers that discourage indexing.

## Caddy example

```caddy
ha.example.com {
  reverse_proxy 127.0.0.1:8123

  header {
    X-Robots-Tag "noindex, nofollow, noarchive"
    Strict-Transport-Security "max-age=31536000; includeSubDomains"
    Referrer-Policy "no-referrer"
  }
}
```

## Nginx example

```nginx
location / {
    proxy_pass http://127.0.0.1:8123;
    proxy_http_version 1.1;

    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    add_header X-Robots-Tag "noindex, nofollow, noarchive" always;
}
```

## HA Cloud

For `mode: cloud`, use the Nabu Casa external URL in notification actions if needed. Inside the Companion App, relative dashboard paths are still preferred.

## Avoid

Do not expose the UniFi RTSPS port, the go2rtc API port, or the UniFi console admin UI.

Everything should enter through Home Assistant on standard HTTPS.
