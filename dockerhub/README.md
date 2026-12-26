# Gibson's Broadband Monitor

**Is your broadband slowing down or repeatedly dropping out?** Keep a continuous record of measured download and upload speeds, latency and detected outages on your own server.

Free, open-source, self-hosted (MIT). No hosted monitoring subscription or external account is required.

## Features in v0.5.2

- Automatic speed tests and historical charts.
- Connectivity checks and outage history.
- PDF provider reports, with measurements, dates and optional notes.
- CSV export and optional ntfy alerts.
- Optional server network usage monitoring, including LAN traffic.
- Dashboard in 16 languages; PDF reports in English, French, German and Spanish.

## Quick start

Supported Linux Docker architectures: amd64 and arm64. On a trusted local network:

```sh
docker run -d --name gibsons-broadband-monitor --restart unless-stopped \
  -p 8765:8765 \
  -v gbm-data:/data \
  -v /proc/1/net:/host/proc/net:ro \
  -e TZ=Europe/London \
  --security-opt=no-new-privileges --cap-drop=ALL \
  --cap-add=CHOWN --cap-add=SETUID --cap-add=SETGID \
  gibbo73/gibsons-broadband-monitor:v0.5.2
```

Open **http://YOUR-SERVER-IP:8765**. The first scheduled test starts shortly after startup.

The read-only host counters mount is optional; omit it if your host does not support it. It measures the selected server interface, including LAN traffic, not whole-home internet usage.

For remote access, set a strong dashboard password and a stable random secret using your deployment environment and use HTTPS through a trusted reverse proxy. Do not expose the unauthenticated dashboard publicly.

## Update without losing history

Back up your data and retain the same /data volume, settings and session secret when recreating the container. Do not delete the database or volume. Check [releases](https://github.com/gibbo1973/gibsons-broadband-monitor/releases) before changing the version.

## Try before installing

- [Interactive sample dashboard](https://gibsons-broadband-monitor.glen-gibson-1899.chatgpt.site) (synthetic demonstration data).
- [Sample PDF report](https://github.com/gibbo1973/gibsons-broadband-monitor/blob/main/assets/demo/provider-report-sample.pdf).
- [Docker installation tutorial](https://youtu.be/-BCTKm5T3bQ).
- [Source and installation instructions](https://github.com/gibbo1973/gibsons-broadband-monitor).
- [Support and feedback](https://github.com/gibbo1973/gibsons-broadband-monitor/issues).

Public beta. Speed tests consume bandwidth; measurements reflect your monitor and chosen test server. Reports do not establish ISP fault or compensation entitlement. If you try it, feedback on your installation and reporting workflow is welcome.
