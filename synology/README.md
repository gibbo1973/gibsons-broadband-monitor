# Install on Synology with Container Manager

Run Gibson's Broadband Monitor on a compatible Synology NAS using its published Docker image. No Synology partnership or developer account is required for this installation. This is an independent community installation, not a Synology Package Center listing or endorsement.

## Before you start

- A NAS on DSM 7.2 or newer with **Container Manager** available in Package Center. Check your model's package compatibility; not every Synology NAS supports it. This guide uses Container Manager's **Project** interface, not the older Docker package.
- Internet access and an available NAS port, **8765** by default.
- A dedicated local folder for the monitoring database. The image supports Linux amd64 and arm64; older 32-bit ARM models are not supported by this image.

The installation file pins **v0.5.2**, including speed history, outage tracking and provider PDF reports. Scheduled speed tests use bandwidth; the initial interval is once an hour.

## 1. Prepare the folders

1. Install **Container Manager** from **Package Center**.
2. Open **File Station** and find the `docker` shared folder. If it does not exist, create a shared folder named `docker` in **Control Panel → Shared Folder** on your chosen volume.
3. Inside `docker`, create `gibsons-broadband-monitor`, then create a `data` folder inside it.
4. Check the folders' full location. The supplied file expects:

   ```text
   /volume1/docker/gibsons-broadband-monitor
   /volume1/docker/gibsons-broadband-monitor/data
   ```

If your shared folder is on another volume, edit the file's `/volume1` data path to match it. Use a dedicated folder, not the root of a shared folder containing other files. The container prepares ownership of this folder and its SQLite files for its application user (UID/GID 10001).

**Already running this app?** Keep its existing `/data` folder and settings. Do not create a second container against the same live database. See the update and migration notes below.

## 2. Download and review the installation file

Download [`docker-compose.yml`](https://raw.githubusercontent.com/gibbo1973/gibsons-broadband-monitor/main/synology/docker-compose.yml) and save it as `docker-compose.yml` (not a `.txt` file).

- Confirm the `/data` source path matches the folder you created.
- Change `TZ: Europe/London` if needed. Dashboard dates use your browser's timezone.
- If port 8765 is occupied, change the **left** number in `"8765:8765"`, for example to `"8766:8765"`.
- The default is for a trusted private LAN. To protect the dashboard, set `DASHBOARD_PASSWORD` to a strong password and uncomment `SECRET_KEY`, replacing its example with a long random secret. Keep these values when updating; do not publish a file containing your password. Compose interprets dollar signs: write a literal `$` in a value as `$$`.

The second, read-only mount `/proc/1/net` → `/host/proc/net` enables optional NAS network-usage logging. It exposes the host's network directory; the app reads its `dev` counters file. Speed testing, outage tracking and reports work without this mount.

## 3. Create the Container Manager project

1. Open **Container Manager → Project → Create**.
2. Give the project a name such as `gibsons-broadband-monitor`.
3. Set the project path to the `docker/gibsons-broadband-monitor` folder you created.
4. Select the option to upload a Compose file and upload your reviewed `docker-compose.yml`. You can also use the editor option and paste its contents.
5. Continue through the wizard. If offered a Web Station portal, skip it for this direct LAN installation; the app uses its published port.
6. Select the option to build/start the project and finish. Container Manager downloads the image from Docker Hub; no local image build is needed.
7. Wait for the container to be running and healthy, then open **http://YOUR-NAS-IP:8765** (or your chosen host port).

If DSM Firewall is enabled, allow that TCP port from your trusted LAN. Avoid router port forwarding for the dashboard. For remote access, configure password protection and HTTPS through a trusted reverse proxy or use a trusted VPN.

## 4. Check the installation

- The dashboard should open; sign in if you set a password.
- A speed test starts shortly after startup. Wait for it to finish and confirm a result appears in Test history.
- Open **Network usage**. With the host mount working, select one NAS interface carrying the traffic you want to observe. Wait for at least two samples, roughly a minute apart, before expecting usage totals.
- Save a setting, stop and start the project, and confirm the result and setting remain. History lives in `data/monitor.sqlite3`, outside the container.

NAS interface names vary. Choose one interface rather than adding together bridge, bond and physical counters, which can count the same traffic twice. NAS traffic includes local file copies and is not whole-household internet usage or an ISP billing meter.

## Updates and backups: keep your history

1. Stop the project before copying its complete `data` folder to a backup location. Stopping first keeps SQLite and any journal files consistent.
2. Review the new release notes and edit the project's image tag to the desired released version, for example `gibbo73/gibsons-broadband-monitor:v0.5.2`.
3. Keep the **same `/data` source folder**, port, password, session secret and other settings.
4. Use Container Manager's project **Build** action to recreate the project with the edited file; ensure it downloads the newly selected image. Start it if necessary, then verify existing history and saved settings.

Recreating the container with the same bind mount preserves history. Do not delete the `data` folder, replace it with an empty folder, or run two instances against it. If recovering from a failed update, stop the app before restoring a complete backup; keep the current folder as a separate copy until recovery is verified. Use a release compatible with the restored database.

To move an existing installation, stop the source, back up and copy its complete data folder to the dedicated Synology data folder, and point `/data` at that copy. Keep the source intact and stopped until you have checked the destination. This installer does not automatically migrate an Unraid or other installation.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Data bind source does not exist | Create the `data` folder and correct the full `/volumeN/...` path. The file deliberately refuses to create a missing host path. |
| Port already allocated | Change only the left-hand port number and use that port in your browser. |
| Cannot write the database / operation not permitted | Check Container Manager logs and the dedicated data folder's DSM permissions/ACLs. Keep CHOWN, SETUID and SETGID in the file: startup needs them to prepare the folder and then runs the app as UID/GID 10001. Do not set a custom `user` or grant everyone access to the whole shared folder. |
| Startup fails on `/proc/1/net`, or host counters remain unavailable | Stop the project, remove the entire optional `/proc/1/net` volume entry, and rebuild it, keeping the `/data` mount. Core monitoring and reports still work; Network usage will show unavailable. Do not substitute the old single-file `/proc/1/net/dev` mount. |
| Dashboard unreachable | Check project/container status and logs, NAS IP, chosen host port and DSM Firewall LAN rule. |
| No speed result yet | Allow the initial test to finish and check logs for connectivity or test-server failures. The NAS and test server can limit measured speed. |

Do not enable privileged mode or mount the Docker socket to troubleshoot this installation.

## Validation and support

The package is checked for valid Compose configuration, Linux Docker startup, host counter access, and retention of seeded history and saved settings after container recreation. These checks do **not** establish a completed installation on Synology hardware. A DSM Container Manager UI installation and DSM-specific permissions still require target-device verification.

For help, [open a GitHub issue](https://github.com/gibbo1973/gibsons-broadband-monitor/issues) with your NAS model, DSM/Container Manager versions, app version and relevant logs. Remove passwords, session secrets and notification URLs.

Synology references: [Container Manager](https://www.synology.com/en-global/dsm/packages/ContainerManager) and [Project documentation](https://kb.synology.com/en-global/DSM/help/ContainerManager/docker_project).
