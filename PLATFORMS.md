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

## Runtipi community store

The official store is currently closed to new applications. This repository provides the supported community-store structure under `apps/`.
In Runtipi 4.5 or newer, use **Settings → App Stores → Add App Store**, with:

```text
https://github.com/gibbo1973/gibsons-broadband-monitor
```

Name it **Gibson's Broadband Monitor**, then select the app from that store.
Choose a dashboard password; Runtipi creates the session secret. App data stays under `${APP_DATA_DIR}/data`.
The package uses native Compose with `x-runtipi` metadata (schema version 2).

## Host counters and existing data

The CasaOS/ZimaOS, Runtipi and Synology packages bind `/proc/1/net` read-only to `/host/proc/net`. This requires a Linux Docker host with that procfs directory available; the app reads its `dev` file. Do not change `HOST_NET_DEV` to a directory.
Monitoring covers one chosen host interface, including LAN traffic. Wait for two samples to see counter differences.

Each platform has its own data directory. These packages do not migrate, replace or reset an existing Unraid installation. To migrate deliberately, stop the source container and back up its complete appdata first; preserve the database and SQLite journal files together. Keep the source intact until the destination history has been checked.

## Validation scope

The distribution workflow checks metadata and Compose configuration, starts each package in Linux Docker, verifies health and host counter availability, and checks that seeded speed history and saved settings survive recreation. Store UI installation still needs validation on the target platform; passing these checks does not claim a completed CasaOS, ZimaOS, Runtipi or Synology UI install.

## TrueNAS SCALE

Source package: `platforms/truenas/ix-dev/community/gibsons-broadband-monitor`.
Official submission: [truenas/apps #6723](https://github.com/truenas/apps/pull/6723), ready for review following runtime testing on 28 November 2026. App-request discussion: [#6725](https://github.com/truenas/apps/issues/6725), opened after the draft. Upstream workflows await maintainer approval.
Requires TrueNAS SCALE 24.10.2.2 or newer. During installation select dedicated persistent storage, a dashboard password and a stable session secret. Host traffic counters are optional and disabled by default.

Official metadata and question schemas, library hash and two template/portal scenarios pass. Runtime tested on amd64 TrueNAS SCALE 25.10.0.1 in a disposable KVM VM using the exact submitted catalogue package. Both ixVolume and host-path installations reached healthy status, completed real speed tests and preserved history after TrueNAS-managed restarts. Verified catalogue/details/edit screens, Web UI launch, password login, saved settings, CSV export, optional read-only host counters and the application running as UID/GID 10001. Other SCALE releases were not runtime tested. The expected icon CDN URL awaits maintainer upload from the source artwork linked in the PR.

## Umbrel

Source package: `platforms/umbrel/gibsons-broadband-monitor`.
Official submission: [getumbrel/umbrel-apps #6438](https://github.com/getumbrel/umbrel-apps/pull/6438), ready for review after runtime testing on 28 November 2026. Synced with the current catalogue on 28 November 2026; GitHub reports no merge conflicts and the official PR lint passed.
Uses port 8766, Umbrel authentication, a per-install app password and session secret, and dedicated persistent SQLite storage. The image is pinned to the public v0.4.1 multi-architecture index.

Official lint with image checks passes with zero errors and three intentional warnings for the read-only host-counter mount, required startup capabilities and no-new-privileges setting; reasons are recorded in the PR. Fresh install, home-screen launch, generated-password login, real scheduled/manual speed tests and a platform-managed restart passed on amd64 umbrelOS 2.0.1 in a disposable KVM VM. History, settings and the signed-in session survived restart; settled logs show successful operation. HTTPS on port 8766 passed certificate verification against the test system's local CA and redirected to HTTPS app-auth. The HTTPS browser workflow also passed after the user acknowledged the local certificate warning: Umbrel sign-in returned to the dashboard on HTTPS port 8766; saved settings, history and real host traffic were visible, and a manually triggered speed test completed successfully. The submission is ready for review. arm64 and older Umbrel releases were not runtime tested.

## YunoHost

Dedicated native package: [`gibsons_broadband_monitor_ynh`](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh).
Official catalogue submission: [YunoHost/apps #3741](https://github.com/YunoHost/apps/pull/3741), ready for review with `state = "working"`, pinned to package commit `feaf20f0b2389a156f1d8246e253225699831245`. Official catalogue acceptance and package CI remain pending; no official quality level is claimed.

Native runtime testing passed on amd64 YunoHost 12.1.43 / Debian 12.15 on 28 November 2026: fresh installation, HTTPS with certificate verification, actual portal sign-in, anonymous/spoofed-identity rejection, user permission restrictions, automatic and manual real speed tests, saved settings, host counters, CSV export and service restart. Native online backup, full purge and restore preserved original measurements, settings and the session secret. Forced same-version upgrade, native domain change, isolated multiple instances and final clean removal also passed. One transient provider response failed correctly and a later manual retry succeeded.

Uses helpers 2.1, a dedicated system user, Python virtual environment, systemd/Waitress on loopback, nginx and YunoHost SSO. Requires a dedicated domain and YunoHost 12.1.17 or newer. arm64 and other YunoHost versions were not runtime tested. These were native lifecycle and HTTPS/SSO protocol checks, not an official CI run or browser automation. See the [validation report](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh/blob/main/doc/VALIDATION.md). AI assistance is disclosed. No runtime package defects were found; outdated documentation was corrected.

## Synology Container Manager

Installation file: [`synology/docker-compose.yml`](synology/docker-compose.yml). Follow the [Synology installation guide](synology/README.md) to create a Container Manager project on a supported DSM 7.2+ NAS.

Uses the published Docker Hub image pinned to **v0.5.2**, port 8765, a dedicated `/volume1/docker/gibsons-broadband-monitor/data` → `/data` bind mount, and optional read-only `/proc/1/net` → `/host/proc/net` host counters. Create the data folder first and change the volume path if needed. Keep the same data folder and settings when updating. The guide covers backups, permissions and running without optional host counters.

Independent community distribution does not require a partnership. Synology declined the partnership proposal, citing its current partnership priorities. This installation is not a native SPK, an official Package Center listing or a Synology endorsement. Automated Linux Docker validation is provided; DSM UI and target-device verification remain outstanding.

## QNAP

The existing Linux amd64/arm64 image can be used on models supporting Container Station; this is separate from a native official App Center listing. QNAP's developer partner application was submitted on 27 November 2026 and its portal confirmed receipt pending review and approval. QNAP's status email confirms the application is Reviewing. Native QPKG packaging, target-device verification and App Center submission remain pending developer approval. No native SPK/QPKG validation or official listing is claimed.

