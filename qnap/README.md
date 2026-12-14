# Install with Container Station on a QNAP NAS

Gibson's Broadband Monitor is an **independent community application**, maintained by its developer. It is not a QNAP product, is not affiliated with or endorsed by QNAP, and is not an official App Center listing or QNAP-verified template. The app retains its own name and artwork. QNAP and Container Station names are used only to identify the installation platform.

**Security reporting contact:** use the private [Report a vulnerability form](https://github.com/gibbo1973/gibsons-broadband-monitor/security/advisories/new). See the project's [security policy](../SECURITY.md). Keep vulnerability details and credentials out of public issues and forum posts. For ordinary installation help, use [GitHub Issues](https://github.com/gibbo1973/gibsons-broadband-monitor/issues).

## Before you start

- A QNAP NAS with **Container Station 3** available for its model and QTS or QuTS hero version. Check compatibility in your NAS App Center before proceeding.
- A **Linux amd64 or arm64** processor supported by the published image. Older 32-bit ARM devices are not supported.
- Internet access, an unused TCP port (8765 by default), and a dedicated local folder for the database.

The installation file uses the published **v0.5.2** image, including speed history, outage tracking, server traffic and provider PDF reports. Full speed tests consume bandwidth and initially run once an hour. This is a Docker Compose application; no QPKG, signing certificate, developer account or partnership is needed to use this file.

## 1. Prepare persistent storage

1. Install and open **Container Station** from your NAS App Center.
2. In **File Station**, locate the shared folder you want to use for containers. This guide uses a shared folder named `Container`. If needed, create a dedicated shared folder through the NAS control panel and adjust the example path.
3. Inside that share, create `gibsons-broadband-monitor`, then a `data` subfolder.
4. Confirm the full host path. The supplied file expects:

   ```text
   /share/Container/gibsons-broadband-monitor/data
   ```

Shared folder names and paths vary. Replace the source path with your NAS's actual path if different. The file refuses to silently create a missing bind source, so a typo cannot quietly start an empty database elsewhere.

Use an app-only data folder, not a share root containing unrelated files. Startup prepares its ownership for the application user (UID/GID 10001). NAS permissions or ACLs must allow access to this dedicated folder; do not grant everyone access to your shares.

**Already running the monitor?** Keep its existing `/data` folder. Do not start two containers against the same live SQLite database. Follow the update or migration instructions below.

## 2. Download and review the installation file

Download [`docker-compose.yml`](https://raw.githubusercontent.com/gibbo1973/gibsons-broadband-monitor/main/qnap/docker-compose.yml). Save it with the `.yml` extension, then review it before pasting it into Container Station:

- Set the `/data` source to the folder you prepared.
- Change `TZ: Europe/London` if appropriate; dashboard dates use your browser's timezone.
- If 8765 is occupied, change only the left-hand number in `"8765:8765"`, for example to `"8766:8765"`.
- The file starts with password protection disabled for a trusted private LAN. To protect the dashboard, set `DASHBOARD_PASSWORD` to a strong password and uncomment `SECRET_KEY`, replacing its example with a long random session secret. Keep both values on updates. Do not upload your configured file to public issues or repositories. Compose treats `$` specially: write a literal dollar sign in a value as `$$`.

The optional read-only `/proc/1/net` → `/host/proc/net` mount supplies NAS traffic counters; the app reads the `dev` file within it. It does not require host networking, privileged mode or the Docker socket. If your NAS blocks this mount, remove that entire volume entry while keeping `/data`. Speed tests, outage tracking and reports still work without host usage logging. Do not replace it with the old single-file `/proc/1/net/dev` mount.

## 3. Create the Container Station application

1. Open **Container Station → Applications → Create**.
2. Name the application `gibsons-broadband-monitor`.
3. Paste the reviewed Compose YAML into the application editor.
4. Select **Validate** and resolve any reported errors before continuing.
5. Optional: in **Advanced Settings**, enable **Default Web URL Port**, select service `gibsons-broadband-monitor` and port `8765` for a shortcut.
6. Select **Create** and wait for the image download and startup to finish. This file uses a prebuilt Docker Hub image; no local build is needed.
7. Open **http://YOUR-NAS-IP:8765** (or your chosen host port). Sign in if you configured a dashboard password.

Allow the selected TCP port from your trusted LAN in the NAS firewall/QuFirewall if necessary. Avoid router port forwarding. For remote access, use a trusted VPN, or configure dashboard authentication and HTTPS through a trusted reverse proxy.

The menu steps follow [QNAP's Container Station 3 guide](https://www.qnap.com/en/how-to/tutorial/article/how-to-use-container-station-3). Labels may differ between versions.

## 4. Verify monitoring and persistence

- Confirm the application is running and inspect its container health and logs.
- Wait for the first speed test to finish and check **History** for its result. NAS hardware, internet connectivity and the test server can affect measured speed.
- Open **Usage**. If the optional mount is working, select one NAS interface carrying the traffic you want to measure. Allow at least two samples, about a minute apart, before expecting totals.
- Save a setting, stop and start the application, then confirm the setting and existing result remain.

The database is stored in the host `data/monitor.sqlite3` file. Interface names vary, especially with Virtual Switch, bridges, bonds and physical adapters. Select one appropriate interface; adding bridge and underlying interface counters can count the same traffic twice. NAS traffic includes local transfers and is not whole-household internet usage or an ISP billing meter.

## Updates, backups and migration

1. Stop the application before backing up its **complete `data` folder**, including any SQLite journal files. Keep the backup outside the live data folder.
2. Review the desired release's notes and pull its image in Container Station. Use an explicit released tag, such as `gibbo73/gibsons-broadband-monitor:v0.5.2`.
3. Open the application and use **Recreate** from the menu next to **Edit**. Change the image tag in the YAML, then select **Update**.
4. Preserve the **same `/data` source**, dashboard password, session secret, port and other settings. Start it if needed and verify the existing history and saved settings.

Recreating the container with the same host data folder retains monitoring history. Do not delete that folder, point to an empty replacement, or run duplicate instances against it. Keep your private configured YAML with your backups so you can restore its paths and credentials.

For a migration, stop the source installation, back up and copy its complete data folder to the QNAP app-only folder, then point this file's `/data` mount at the copy. Keep the source intact and stopped until the destination history is verified. This installation file does not automatically migrate or modify an Unraid, Synology or other existing installation. For recovery, stop the app before restoring a complete backup, retain the current folder separately, and use a release compatible with the restored database.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Bind source does not exist | Create the `data` folder and correct the full `/share/...` path. Do not disable the missing-path check to hide a typo. |
| Permission denied / cannot write database | Check the dedicated folder's QTS/QuTS hero permissions and ACLs and inspect application logs. Keep CHOWN, SETUID and SETGID: startup needs them to prepare storage before dropping to UID/GID 10001. Do not force a different `user`, enable privileged mode, or loosen permissions on unrelated shares. |
| Host counters mount fails | Remove the complete optional `/proc/1/net` volume entry and recreate, preserving `/data`. Core monitoring still works; host usage will be unavailable. |
| Port already allocated | Change only the host side of the port mapping and use that port in your browser. |
| Dashboard unreachable | Check application/container state, logs, NAS address, published host port and trusted-LAN firewall rule. |
| No compatible image | Confirm the NAS is Linux amd64 or arm64 and its Container Station version supports Docker Compose. This image does not support 32-bit ARM. |

## Validation and support scope

Automated package checks cover Compose configuration, Linux Docker startup, health, optional host counters and retention of seeded measurements and settings after container recreation, including operation without the counters mount. These checks do **not** certify QNAP hardware or complete a QTS/QuTS hero Container Station UI installation. A target-device installation and NAS-specific folder permissions still need verification.

For support, include the NAS model, QTS/QuTS hero and Container Station versions, app version and relevant logs in a [GitHub issue](https://github.com/gibbo1973/gibsons-broadband-monitor/issues). Remove passwords, session secrets and notification URLs. For security issues, contact the developer privately through [Report a vulnerability](https://github.com/gibbo1973/gibsons-broadband-monitor/security/advisories/new), as described in [SECURITY.md](../SECURITY.md).
