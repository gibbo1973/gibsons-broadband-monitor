# Installation platforms

## Docker Hub

The **Docker Hub mirror** workflow copies an existing stable, tested GHCR image without rebuilding it.
Before the first publish, create a public Docker Hub repository named `gibsons-broadband-monitor`.
In this GitHub repository, set the Actions variable `DOCKERHUB_USERNAME` to the Docker Hub username and the Actions secret `DOCKERHUB_TOKEN` to a Docker Hub token permitted to push that repository.
Never put the token in a file, issue or chat. Run **Actions → Docker Hub mirror → Run workflow**, version `v0.4.1`.
Use `dockerhub/README.md` for the Hub overview and the short description:

> Self-hosted broadband speed, latency, outage and server network usage monitoring.

Future stable GitHub releases trigger the mirror automatically. GHCR publishing remains independent.
No Docker Hub listing is implied until the mirror workflow has succeeded and public tags are visible.

## CasaOS / ZimaOS

Package: [`casaos/Apps/GibsonsBroadbandMonitor/docker-compose.yml`](casaos/Apps/GibsonsBroadbandMonitor/docker-compose.yml).
Import the Compose file through the platform's custom installation interface. Its default data path is `/DATA/AppData/$AppID/data`; the platform resolves `$AppID`. Confirm that the displayed path is a dedicated directory before installing.
The default web port is 8765; change the host port if already in use. Configure a dashboard password before remote use.
Submitted to the official ZimaOS store: [IceWhaleTech/CasaOS-AppStore #1188](https://github.com/IceWhaleTech/CasaOS-AppStore/pull/1188). The submission is open; it is not an approved catalogue listing.

### Updating an existing installation

The independent package provides v0.5.2 for amd64 and arm64 Linux Docker hosts. Stop the container and back up its complete data directory before updating. Update the image to `ghcr.io/gibbo1973/gibsons-broadband-monitor:v0.5.2` while retaining the existing resolved `/DATA/AppData/$AppID/data` mapping, authentication settings, environment variables and host port. Do not delete app data. No database migration or new configuration is required. Verify dashboard access, history, settings and provider PDF reports after updating.

## Runtipi community store

The official store is currently closed to new applications. This repository provides the supported community-store structure under `apps/`.
In Runtipi 4.5 or newer, use **Settings → App Stores → Add App Store**, with:

```text
https://github.com/gibbo1973/gibsons-broadband-monitor
```

Name it **Gibson's Broadband Monitor**, then select the app from that store.
Choose a dashboard password; Runtipi creates the session secret. App data stays under `${APP_DATA_DIR}/data`.
The package uses native Compose with `x-runtipi` metadata (schema version 2).

### Updating an existing installation

Refresh the independent community store and select the v0.5.2 update. Back up the complete `${APP_DATA_DIR}/data` directory with the container stopped. Retain the existing `GBM_DASHBOARD_PASSWORD` and `GBM_SECRET_KEY` values. Do not uninstall or delete persistent data. Verify authentication, history, settings and provider PDF reports after updating.

## Host counters and existing data

The CasaOS/ZimaOS, Runtipi and Synology packages bind `/proc/1/net` read-only to `/host/proc/net`. This requires a Linux Docker host with that procfs directory available; the app reads its `dev` file. Do not change `HOST_NET_DEV` to a directory.
Monitoring covers one chosen host interface, including LAN traffic. Wait for two samples to see counter differences.

Each platform has its own data directory. These packages do not migrate, replace or reset an existing Unraid installation. To migrate deliberately, stop the source container and back up its complete appdata first; preserve the database and SQLite journal files together. Keep the source intact until the destination history has been checked.

## Validation scope

The distribution workflow checks metadata and Compose configuration, starts each package in Linux Docker, verifies health and host counter availability, and checks that seeded speed history and saved settings survive recreation. Store UI installation still needs validation on the target platform; passing these checks does not claim a completed CasaOS, ZimaOS, Runtipi or Synology UI install.

## TrueNAS SCALE

### Install as a custom app

Gibson's Broadband Monitor can be installed through the Docker Compose editor on TrueNAS SCALE 24.10 or later. This custom installation is independent of the official catalogue submission. The example uses the published multi-architecture v0.5.2 image. The YAML has been checked locally and still needs an end-to-end test in the TrueNAS UI.

1. Create a dedicated dataset for the monitor. For example, create `tank/gibsons-broadband-monitor` if your pool is named `tank`. Use a dataset dedicated to the app because the container prepares the folder's ownership at startup.
2. Open **Apps → Discover Apps → ⋮ → Install via YAML**. Give the app a name such as `gibsons-broadband-monitor`. See the [TrueNAS custom app instructions](https://www.truenas.com/docs/scale/25.10/scaleuireference/apps/installcustomappscreens/).
3. Paste the YAML below. Replace the dataset path and both credential placeholders before saving. Use a strong dashboard password and a stable random session secret. For a literal dollar sign in a credential, enter `$` in the Compose editor.
4. Once the app is running, open `http://YOUR-TRUENAS-IP:8765` from your local network. If port 8765 is in use, change the first number in `"8765:8765"` and use that port in your browser.

```yaml
services:
  monitor:
    image: gibbo73/gibsons-broadband-monitor:v0.5.2
    restart: unless-stopped
    ports:
      - "8765:8765"
    environment:
      DASHBOARD_PASSWORD: "replace-with-a-strong-password"
      SECRET_KEY: "replace-with-a-long-random-session-secret"
    volumes:
      - type: bind
        source: /mnt/tank/gibsons-broadband-monitor
        target: /data
        bind:
          create_host_path: false
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    cap_add:
      - CHOWN
      - SETUID
      - SETGID
```

This example enables speed tests, outage tracking and reports. Keep the same dataset and session secret when updating to retain your history and login state.

### Official catalogue status

[TrueNAS closed PR #6723](https://github.com/truenas/apps/pull/6723) without merging on 1 December 2026. The [app request #6725](https://github.com/truenas/apps/issues/6725) is still open. The [final catalogue package](https://github.com/gibbo1973/truenas-apps/tree/35712787dfb60476b3c78a6d5023d5f7a51d1c5e/ix-dev/community/gibsons-broadband-monitor) passed local template and catalogue metadata checks. Its official CI jobs did not run and that revision still needs a live TrueNAS install test. The live test on 28 November covered earlier commit `ea1aafdc`.

## Umbrel

Source package: `platforms/umbrel/gibsons-broadband-monitor`.
Official submission: [getumbrel/umbrel-apps #6438](https://github.com/getumbrel/umbrel-apps/pull/6438), ready for review after runtime testing on 28 November 2026. Synced with the current catalogue on 28 November 2026; GitHub reports no merge conflicts and the official PR lint passed.
Uses port 8766, Umbrel authentication, a per-install app password and session secret, and dedicated persistent SQLite storage. The image is pinned to the public v0.4.1 multi-architecture index.

Official lint with image checks passes with zero errors and three intentional warnings for the read-only host-counter mount, required startup capabilities and no-new-privileges setting; reasons are recorded in the PR. Fresh install, home-screen launch, generated-password login, real scheduled/manual speed tests and a platform-managed restart passed on amd64 umbrelOS 2.0.1 in a disposable KVM VM. History, settings and the signed-in session survived restart; settled logs show successful operation. HTTPS on port 8766 passed certificate verification against the test system's local CA and redirected to HTTPS app-auth. The HTTPS browser workflow also passed after the user acknowledged the local certificate warning: Umbrel sign-in returned to the dashboard on HTTPS port 8766; saved settings, history and real host traffic were visible, and a manually triggered speed test completed successfully. The submission is ready for review. arm64 and older Umbrel releases were not runtime tested.

## YunoHost

### Direct native installation

**Available now through independent distribution.**

Gibson's Broadband Monitor can be installed directly on YunoHost without Docker or official catalogue admission.

```bash
sudo yunohost app install https://github.com/gibbo1973/gibsons_broadband_monitor_ynh
```

- Native package version: 0.4.1~ynh1.
- Minimum YunoHost version: 12.1.17.
- Architectures: amd64 and arm64.
- Requires a dedicated domain or subdomain.
- Uses YunoHost SSO, nginx, systemd and persistent SQLite storage.

See the [full installation, upgrade and backup guide](doc/INSTALL_YUNOHOST.md).

### Validation

Native runtime testing passed on 28 November 2026 using amd64, YunoHost 12.1.43 and Debian 12.15.

Testing covered installation, HTTPS, authentication, access permissions, real speed measurements, host traffic counters, CSV export, service restart, backup and restoration, same-version upgrades, domain changes and isolated multiple instances.

Historical measurements, saved settings and the session secret were preserved during the tested upgrade and backup/restore procedures.

ARM64, other YunoHost versions and cross-version upgrades remain untested.

[Full validation report](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh/blob/feaf20f0b2389a156f1d8246e253225699831245/doc/VALIDATION.md).

### Official catalogue status

The [official catalogue submission #3741](https://github.com/YunoHost/apps/pull/3741) has not been approved.

On 2 December 2026, a catalogue reviewer [confirmed that catalogue admission is not required for direct installation](https://github.com/YunoHost/apps/pull/3741#issuecomment-7330566228).

The native package is independently maintained. Official catalogue CI, an official quality level and independent security review are not claimed.

[Native package repository](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh) · [Package issues and support](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh/issues)

## Synology Container Manager

Installation file: [`synology/docker-compose.yml`](synology/docker-compose.yml). Follow the [Synology installation guide](synology/README.md) to create a Container Manager project on a supported DSM 7.2+ NAS.

Uses the published Docker Hub image pinned to **v0.5.2**, port 8765, a dedicated `/volume1/docker/gibsons-broadband-monitor/data` → `/data` bind mount, and optional read-only `/proc/1/net` → `/host/proc/net` host counters. Create the data folder first and change the volume path if needed. Keep the same data folder and settings when updating. The guide covers backups, permissions and running without optional host counters.

Independent community distribution does not require a partnership. Synology declined the partnership proposal, citing its current partnership priorities. This installation is not a native SPK, an official Package Center listing or a Synology endorsement. Automated Linux Docker validation is provided; DSM UI and target-device verification remain outstanding.

## QNAP

The existing Linux amd64/arm64 image can be used on models supporting Container Station; this is separate from a native official App Center listing. QNAP's developer partner application was submitted on 27 November 2026 and its portal confirmed receipt pending review and approval. QNAP's status email confirms the application is Reviewing. Native QPKG packaging, target-device verification and App Center submission remain pending developer approval. No native SPK/QPKG validation or official listing is claimed.

