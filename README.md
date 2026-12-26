# Gibson's Broadband Monitor

**See how your broadband performs over time - including when the connection fails.**

A free, open-source broadband monitor for Unraid, Docker, YunoHost and other self-hosted platforms. If your connection slows down or drops out, keep a history of measured speeds and detected outages. On v0.5.0 and later, export a PDF report to discuss with your broadband provider. Your history stays on your server; no external account is required.

[Install on Unraid](#install-on-unraid-prebuilt-image) · [Install with Docker](#quick-start-with-docker) · [Docker Hub](https://hub.docker.com/r/gibbo73/gibsons-broadband-monitor) · [Install on Synology](synology/README.md) · [Install on TrueNAS](PLATFORMS.md#truenas-scale) · [Install on YunoHost](doc/INSTALL_YUNOHOST.md) · [Install on Umbrel](doc/INSTALL_UMBREL.md) · [Other platforms](PLATFORMS.md) · [Provider reports](#broadband-provider-reports) · [Help & upgrades](#troubleshooting-and-upgrades) · [Unraid support forum](https://forums.unraid.net/topic/201461-gibsons-broadband-monitor-v050-speed-history-outage-tracking-and-provider-pdf-reports/)

[![Gibson's Broadband Monitor dashboard - synthetic demonstration data](assets/demo/overview.png)](https://youtu.be/gEYj44pg4nI)

**[Visit the website and try the interactive sample dashboard](https://gibsons-broadband-monitor.glen-gibson-1899.chatgpt.site)**

Explore fictional speed history, outages and a simplified provider-report preview in your browser. The sample dashboard does not run speed tests or monitor your connection.

**[Watch the 42-second Short](https://www.youtube.com/shorts/1rQIDVUepro)** · [Watch the narrated demo](https://youtu.be/gEYj44pg4nI) · [View a sample provider report](assets/demo/provider-report-sample.pdf)

The Short, narrated demo and installation tutorial have English narration with English, French, German and Spanish subtitles. Translated titles and descriptions are available in French, German and Spanish.

*The demo and sample report use clearly labelled synthetic data. They illustrate the interface, not a real broadband connection.*

## Why run it?

- **Spot recurring slowdowns.** Compare recorded speeds across days, weeks and months.
- **Keep a connection history.** Review detected outages alongside successful and failed speed tests.
- **Have a clearer conversation with your provider.** Export a PDF summary, with dates, measured speeds and the limits of the observations.
- **Keep control of your data.** Local history, CSV export and an optional dashboard password; no hosted monitoring subscription.
- **Use your own language.** The dashboard supports 16 languages. Provider reports are available in English, French, German and Spanish.

The monitor needs an always-on Docker host or supported server. Full speed tests use bandwidth. Measurements reflect the host and selected test server; they do not establish ISP fault. See [how outages are measured](#how-outages-are-measured).

[![Docker Hub pulls](https://img.shields.io/docker/pulls/gibbo73/gibsons-broadband-monitor?label=Docker%20Hub%20pulls&logo=docker)](https://hub.docker.com/r/gibbo73/gibsons-broadband-monitor)
[![GitHub Container Registry pulls](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fghcr-badge.elias.eu.org%2Fapi%2Fgibbo1973%2Fgibsons-broadband-monitor&query=downloadCount&label=GitHub%20GHCR%20pulls&logo=github&color=blue)](https://github.com/users/gibbo1973/packages/container/package/gibsons-broadband-monitor)


*Image pulls include downloads and updates; they are not a count of unique users. Badges may be cached.*

> **Project status:** Public beta. Test critical results against another reference and [report problems](https://github.com/gibbo1973/gibsons-broadband-monitor/issues). Platform catalogue submissions and approvals are tracked separately in the [platform guide](PLATFORMS.md).

## Quick start with Docker

**[Watch the Docker installation tutorial](https://youtu.be/-BCTKm5T3bQ)** — narrated setup, opening the dashboard and keeping your history when updating.

On a trusted private network, run the published image:

```sh
docker run -d \
  --name gibsons-broadband-monitor \
  --restart unless-stopped \
  -p 8765:8765 \
  -v gibsons-broadband-data:/data \
  -e TZ=Europe/London \
  ghcr.io/gibbo1973/gibsons-broadband-monitor:latest
```

Open **http://YOUR-SERVER-IP:8765**. The first scheduled speed test starts shortly after startup, and history builds as observations are collected. Keep the data volume when updating.

This starts speed testing, outage tracking and provider reports. Optional **Server Network Usage** also needs the read-only Linux host mount described [below](#server-network-usage-v040-beta1). Set a dashboard password and use HTTPS through a trusted reverse proxy before allowing remote access.

Prefer Docker Hub? The verified v0.5.2 image is available as `gibbo73/gibsons-broadband-monitor:v0.5.2` for amd64 and arm64. [Docker Hub installation instructions](dockerhub/README.md).

## Broadband provider reports

Open **Test history → Provider report** (or **Provider report** in the desktop sidebar), choose a period and report language, then select **Download provider report (PDF)**. The report page follows your dashboard language for English, French, German and Spanish; other dashboard languages fall back to English.

- Last 7, 30, 90 or 365 days, all retained history, or custom UTC dates.
- Successful/failed test counts, average/minimum/maximum speeds, latency and jitter.
- Recorded connectivity-check percentage, observation dates and outage events.
- Optional provider name, connection reference and notes, included in the PDF without saving them in the database.
- Up to 100 recent speed attempts and 100 outage details; statistics include all matching observations.

Reports are generated on your monitor, without a cloud report service. The form and PDFs support English, French, German and Spanish, including localized dates and number formatting. Your provider name, reference and notes stay as entered. Embedded fonts support Western European text; unsupported characters appear as `?`. Review the PDF before sharing it. Missing periods remain unknown, and the report neither proves ISP fault nor establishes compensation entitlement. [Report details](docs/provider-reports.md).

## What's included

Features below describe the current Docker release; platform packages pinned to older versions may differ.

- Clean responsive navy dashboard, cyan download and mint upload readings, purple ping readings
- Smooth **monotone curved** time-series charts: no invented peaks, and failed tests break chart lines
- 24h, 7d, 30d, 90d, 1y, all-time and custom date ranges
- Hourly full speed tests by default, powered by [speedtest-go](https://github.com/showwin/speedtest-go) v1.8.3
- Lightweight dual-endpoint HTTPS availability tests every 30 seconds
- Outage start/end detection with two consecutive failures required to begin an event
- Selectable **24h, 7d, 30d, 90d, 1y and all-time uptime/outage totals**, based on recorded connectivity probes and outages that overlap each period
- **Selectable historical statistics (24h to all time):** actual average, minimum and maximum download, upload, ping and jitter across successful measurements
- **Server Network Usage:** full-size dashboard with downloaded/uploaded/total bytes, daily or monthly traffic graphs, month-to-date and observed daily averages, selected physical/bridge interface, and optional visual monthly usage warning; read-only host counter mount required
- Optional **ntfy phone alerts** for connection outages, restorations and slow download speeds; queued while offline and sent on reconnection
- SQLite storage in `/data`, with no automatic deletion
- Broadband provider PDF reports, recent test/outage tables and full speed-test CSV export
- Adjustable test interval and low-speed warning threshold from the UI
- Optional password for dashboard access; no external account or analytics service
- Dashboard and sign-in screen localized in **16 languages**, with automatic browser detection and a manual language selector
- Square-cropped app icon derived from the original brand graphic (original proportions preserved; no stretching)

**Requirements:** An always-on supported server, internet connectivity and persistent storage for the SQLite database.

Docker installations support amd64 and arm64. YunoHost also has a dedicated native package that does not require Docker.

## Languages

Version **0.2.0-beta.1** supports **16 interface languages**:

English, French, German, Spanish, Italian, Dutch, Portuguese, Polish, Japanese, Simplified Chinese, Traditional Chinese, Swedish, Korean, Arabic, Danish and Norwegian Bokmål.

- The dashboard opens in the user's preferred **browser language**, falling back to English for unsupported languages.
- Users can choose a language manually under **Settings → Language** or on the password sign-in page. This preference is saved in the browser, not in the monitoring database.
- Dates, times and relative-time labels follow the selected language.
- All interface translation files are bundled locally in the same Docker image. No internet translation API, additional container, or third-party frontend dependency is needed.
- The application name **Gibson's Broadband Monitor** stays the same in every language. The Unraid Community Applications listing uses a separate template and may continue to appear in English.

Translations are maintained in `app/static/locales/`. Please report any wording or layout issues in GitHub Issues, particularly for languages that read right-to-left.

## Other installation platforms

For QNAP Container Station, use the [installation file and step-by-step guide](qnap/README.md). For Synology Container Manager, use the [installation file and step-by-step guide](synology/README.md). These are independent community installations. Docker Hub publishing and other platform packages are described in the [platform guide](PLATFORMS.md). Catalogue submissions and approvals are separate from community installation files. Report security issues privately through the [security reporting contact](SECURITY.md).

## Install on YunoHost

Gibson's Broadband Monitor is available as a native YunoHost application without Docker.

Install directly from the independently maintained package repository:

```bash
sudo yunohost app install https://github.com/gibbo1973/gibsons_broadband_monitor_ynh
```

Requires YunoHost 12.1.17 or newer and a dedicated domain or subdomain.

The native package currently provides v0.4.1 and has passed manual installation, authentication, backup, restoration and same-version upgrade testing.

Direct installation does not require official catalogue approval. This package is independently maintained and is not currently an approved YunoHost catalogue listing.

**[Full YunoHost installation and upgrade guide](doc/INSTALL_YUNOHOST.md)** · [Native package repository](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh)

## Install on Unraid (prebuilt image)

Use the Unraid **Docker > Add Container** interface (no local image build required), or import the prepared template in `unraid/gibsons-broadband-monitor.xml`.

- **Name:** `gibsons-broadband-monitor`
- **Repository:** `ghcr.io/gibbo1973/gibsons-broadband-monitor:latest`
- **Network:** `bridge`; **Privileged:** off
- **Port:** host `8765` -> container `8765/tcp`
- **Persistent app data:** host `/mnt/user/appdata/gibsons-broadband-monitor` -> container `/data` (read/write)
- **Host network directory:** host `/proc/1/net` → container `/host/proc/net` (**read-only**, required for host-wide traffic logging)
- **Environment:** `TZ=Europe/London` (change timezone as appropriate)
- **WebUI:** `http://[IP]:[PORT:8765]/`

Open `http://YOUR-UNRAID-IP:8765`. The first speed test runs soon after startup. Graphs build up with actual test history. A different free **host** port can be used if 8765 is occupied.

For any public or remote access, set `DASHBOARD_PASSWORD` and a long random `SECRET_KEY`, and use HTTPS through a secure reverse proxy. Keep the dashboard on a trusted private network by default.

Update the image through Unraid Docker's **Check for Updates**. The `/data` mapping preserves measurements across container updates. Do not delete the appdata directory unless you intend to delete recorded results.

**Existing Unraid installations:** Version 0.4.1 uses a read-only directory mount for **Server Network Usage**. Updating the image alone leaves existing container paths in place. In **Unraid → Docker → Edit**, replace the old `/proc/1/net/dev` → `/host/proc/net/dev` mapping with host `/proc/1/net` → container `/host/proc/net` and set the access mode to **Read Only**. If there is no existing counters mapping, choose **Add another Path**. Keep the existing `/data` mapping and bridge networking, then select **Apply**.

## Alerts and notifications (optional)

Version **0.3.0-beta.1** adds optional phone notifications through [ntfy](https://ntfy.sh/), an open-source push notification service. Notifications are **disabled until you configure an ntfy topic URL**.

1. Install the **ntfy** mobile app, or use a trusted self-hosted ntfy server.
2. Create a long, difficult-to-guess topic name or use an authenticated self-hosted topic. Public ntfy topics are not private merely because their names are obscure.
3. In Unraid, go to **Docker → Gibson's Broadband Monitor → Edit**, switch to advanced view if necessary, and add an **environment variable**:
   - Name: `ALERT_NTFY_URL`
   - Value: `https://ntfy.sh/YOUR-LONG-UNIQUE-TOPIC` (or your self-hosted ntfy topic URL)
4. Apply the container change, open the dashboard, and visit **Settings → Notifications**.
5. Choose outage, restoration and/or slow-speed alerts, save settings, and use **Send test notification**. Subscribe to that same topic in the ntfy mobile app.

The URL is read only from the container's environment and is **not returned by the dashboard API**. Use HTTPS for notification transport. The app does not store any credentials in the monitoring database.

**Important:** A broadband outage also prevents the server from reaching internet notification services. The app **queues outage notifications locally** and delivers them **after two successful connectivity checks** once service returns. Do not rely on these delayed notifications for safety-critical or time-sensitive outage detection. Notifications are retried after failed delivery; queue records remain in the local SQLite database.

Slow-speed alerts trigger once when a successful speed test falls below the threshold configured in Settings, and re-arm after a normal-speed result. They are disabled by default; outage and recovery alerts are enabled by default once a topic URL is configured.

## Statistics

The dashboard's **Connection statistics** section supports **24 hours, 7 days, 30 days, 90 days, 1 year (rolling 365 days), and all time**, with 30 days selected by default. It shows arithmetic averages and recorded minima/maxima for download, upload, ping and jitter using successful tests; missing readings appear as dashes. These are actual measurements, not estimated speeds. The statistics area also updates the **uptime percentage and number of outages** at the top of the overview for the selected period (outages include those overlapping the period, even if they began earlier). Uptime is the proportion of successful HTTP connectivity probes among recorded checks, **not an ICMP packet-loss measurement or time-weighted SLA guarantee**. When less than a year's history exists, the 1-year and all-time views use only the measurements actually collected and display the date of the oldest test in the period.

## Server Network Usage (v0.4.0-beta.1)

The **Network usage** tab uses the same dark navy layout as the rest of the dashboard and shows real bytes received (**downloaded**) and transmitted (**uploaded**) by **one selected host network interface**. Choose **Auto** (prefers Unraid's `br0`, then `bond0`, then `eth0`) or select another interface. The interface selection and monthly warning level are stored locally in `/data/monitor.sqlite3`.

- **Graph and totals:** 24 hours (hourly buckets), 7/30/90 days (daily buckets), one rolling year or all time (monthly buckets), plus CSV export of actual recorded buckets.
- **Sampling:** readings every 60 seconds from `/host/proc/net/dev` inside the read-only host directory mount. Counter differences are retained in SQLite. Reboots, counter resets and monitoring gaps longer than 210 seconds start a fresh baseline rather than inventing usage. The first sample establishes a baseline, so meaningful totals start after the next sample. Data is not backfilled.
- **Monthly totals:** current UTC calendar month, plus average daily transfer after at least 24 hours of actively observed sample intervals (the dashboard shows a collecting state until then, rather than extrapolating a daily rate from the first few minutes). You can set an optional monthly warning level in GB (0 to disable); a progress bar highlights the threshold. This is an **in-dashboard warning**, not a phone notification.
- **Scope:** server network traffic (including SMB/NFS LAN file copies, Docker traffic and internet transfers), **not whole-home internet usage or an ISP billing meter**. For accurate totals, use **one** host interface; summing a bridge and its underlying physical interface can double-count traffic.
- **Security:** the read-only mount exposes the host procfs network directory to the container. The app reads only its `dev` counters file. It requires no Docker socket, privilege escalation, host networking, router credentials or external account. Without the mount, the dashboard marks host-usage logging as unavailable.

## Screenshots and demo

[Watch the 42-second vertical overview](https://www.youtube.com/shorts/1rQIDVUepro) for speed history, detected interruptions and provider reports. Its related-video link opens the Docker installation tutorial.

The [narrated walkthrough on YouTube](https://youtu.be/gEYj44pg4nI) shows the actual dashboard with synthetic sample data, followed by the report workflow. Narration is AI-generated using HeyGen's Joanna voice. No private network history is used. The [original silent 60-second demo](assets/demo/gibsons-broadband-monitor-demo.mp4) is also available.

[Overview](assets/demo/overview.png) · [Test history](assets/demo/history.png) · [Outage history](assets/demo/outages.png) · [Report form](assets/demo/report.png)

To run the same safe demonstration locally, install the project requirements and run:

```sh
python scripts/run-demo.py --data-dir /tmp/gibsons-demo-new --port 8876
```

Open http://127.0.0.1:8876. Choose a fresh data directory; the script refuses to overwrite an existing database. It does not run speed tests or send notifications. [Demo notes and captions](assets/demo/README.md).

## Docker Compose install

If Docker Compose is available on your host, from the project folder:

```sh
docker compose up -d --build
```

Compose persists the database in the Docker named volume `gbm-data`. Do not delete that volume if you want to retain historical data. This Compose example is for a local/LAN installation; set a dashboard password before remote access.

## Application configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `8765` | App listening port (Docker image starts Waitress on 8765) |
| `DATA_DIR` | `/data` | Persistent SQLite directory |
| `HOST_NET_DEV` | `/host/proc/net/dev` | Path inside the container to the host interface counters file |
| `SPEED_INTERVAL_MINUTES` | `60` | Initial full speed-test interval (min 15, max 1440) |
| `PROBE_INTERVAL_SECONDS` | `30` | Initial availability-test interval (min 15, max 3600) |
| `SLOW_DOWNLOAD_MBPS` | `100` | Initial low-speed flag, editable in UI |
| `SPEEDTEST_SERVER_ID` | blank | Optional numerical speedtest.net server ID |
| `DASHBOARD_PASSWORD` | blank | Password protection for the dashboard/API |
| `SECRET_KEY` | random per start | Session cookie signing secret, recommended when password is set |
| `TZ` | `Europe/London` | Container timezone; displayed dates use the browser's local timezone |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

UI changes are saved in SQLite and override the initial defaults. An already scheduled test may run once at its previous interval after you save new settings.

## How outages are measured

Each connectivity check attempts Google's `generate_204` HTTPS endpoint, then Cloudflare's diagnostic endpoint. If **both** are unreachable, that probe fails. Two consecutive failures open an outage event, and two consecutive successes close it. This reduces false alarms but isn't proof that your ISP itself was at fault: DNS, upstream services, or the monitor's host may be responsible.

The *ping* digital reading comes from the speedtest server and is different from the lightweight HTTPS probe response time. Tests use real traffic; frequent tests can consume a lot of data and temporarily affect other internet users. The recorded performance belongs to the selected third-party test server and can differ from the broadband line's nominal speed.

## Support and feedback

Have you installed the monitor? Feedback on your platform, setup and provider reporting would help improve it. If you find it useful, a GitHub star helps others discover the project.

For installation help, questions and discussion, visit the [Gibson's Broadband Monitor support topic on the Unraid forum](https://forums.unraid.net/topic/201461-gibsons-broadband-monitor-v050-speed-history-outage-tracking-and-provider-pdf-reports/).

For reproducible bugs or feature requests, [open a GitHub issue](https://github.com/gibbo1973/gibsons-broadband-monitor/issues). Include your app version and platform, and remove passwords, notification topic URLs and other private information from screenshots or diagnostics.

## Troubleshooting and upgrades

> [!IMPORTANT]
> **Unraid startup error mentioning `/proc/1/net/dev`?** Go to **Docker → Gibson’s Broadband Monitor → Edit**. Edit the **Host Network Counters** path and select **Apply**.
>
> - **Host Path** `/proc/1/net`
> - **Container Path** `/host/proc/net`
> - **Access Mode** Read Only
>
> Keep your `/data` mapping to preserve your history. You can also remove the old counters mapping to get speed tests and outage tracking running while you leave Server Network Usage disabled. See the [upgrade guide](RELEASE_GUIDE.md#existing-unraid-container-update-the-network-counters-mount).


## Development & tests

```sh
python -m pip install -r requirements.txt
DISABLE_SCHEDULER=1 python -m unittest discover -s tests -v
node --check app/static/app.js
```

The `--json` output from `speedtest-go` includes `servers[0].dl_speed` and `.ul_speed` as bytes/second and `latency`/`jitter` in nanoseconds; the application converts them to Mbps and milliseconds. These are checked in tests with documented fixture-shaped records.

### Community Applications status

Gibson's Broadband Monitor is listed in [Unraid Community Applications](https://ca.unraid.net/apps/gibsons-broadband-monitor-1yhfuhb0orqsor). Search the Apps tab for **Gibsons-Broadband-Monitor**. Catalogue text and screenshots may lag behind GitHub until Unraid's next catalogue refresh.

Existing users can update through Unraid Docker's **Check for Updates**, keeping the existing `/data` mapping and other settings. Provider reports are available in v0.5.0 and later.

The app is still a beta. Contributions, installation feedback and issue reports are welcome. Please include your app version and platform, and remove passwords or notification topic URLs from diagnostic details.

## Credits and licences

Gibson's Broadband Monitor is MIT licensed (see `LICENSE`). The broadband testing engine is the independent MIT-licensed [showwin/speedtest-go](https://github.com/showwin/speedtest-go), built from upstream during the Docker build. Flask and Waitress retain their respective licences. No third-party runtime CDN is needed for the dashboard.
