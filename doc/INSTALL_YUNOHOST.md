# Install Gibson's Broadband Monitor on YunoHost

Gibson's Broadband Monitor is available as a native, independently maintained YunoHost application. Docker is not required.

Monitor your broadband speeds, latency, connection outages and server network traffic, with historical measurements stored locally on your server.

## Availability

Direct installation is available without official YunoHost catalogue admission.

The native package has passed manual runtime and lifecycle testing. It is not currently an approved YunoHost catalogue application and has not been assigned an official package quality level.

## Prerequisites

- YunoHost 12.1.17 or newer.
- AMD64 or ARM64 Linux server.
- Administrator access with sudo privileges.
- A dedicated domain or subdomain configured in YunoHost.
- A valid HTTPS certificate.
- Working internet access for installation and monitoring.
- At least 150 MB of available disk space and 256 MB of available RAM, with additional capacity for historical measurements and backups.

Runtime validation was completed on AMD64 with YunoHost 12.1.43 and Debian 12.15. ARM64 and other YunoHost versions have not yet been runtime tested.

## Package version

The validated native package is version **0.4.1~ynh1**, containing Gibson's Broadband Monitor v0.4.1.

Features introduced in later upstream releases, including broadband provider PDF reports, are not available in this native version.

## Installation

Connect to your YunoHost server using SSH and run:

```bash
sudo yunohost app install https://github.com/gibbo1973/gibsons_broadband_monitor_ynh
```

Follow the installation prompts:

1. Confirm installation of the independently maintained application.
2. Select a dedicated domain or subdomain, such as broadband.example.com.
3. Select the YunoHost user group permitted to access the application. The default is all registered users.
4. Allow the installation to complete.

The application requires the root URL of its selected domain. Installation under a subpath is not supported.

Keep access restricted to authenticated users unless you deliberately intend to make your monitoring dashboard public.

## Opening the dashboard

Sign in to your YunoHost user portal and select Gibson's Broadband, or visit your chosen domain directly:

```text
https://broadband.example.com/
```

The first automatic speed test should begin shortly after startup. Historical charts populate as measurements are collected.

You can also initiate a manual speed test from the dashboard.

Full speed tests consume internet bandwidth. Server network counters include local network traffic and do not represent whole-home internet usage or ISP billing totals.

## Native integration

The package uses:

- A dedicated system user.
- A Python virtual environment.
- A systemd-managed application service.
- A local-only application listener behind nginx.
- YunoHost single sign-on and access permissions.
- Dedicated persistent SQLite storage.

No Docker container or manually exposed application port is required.

## Backing up your data

Create a YunoHost application backup before upgrading:

```bash
sudo yunohost backup create --apps gibsons_broadband_monitor
```

List available backups:

```bash
sudo yunohost backup list
```

The native backup script creates a consistent SQLite snapshot, including historical measurements and saved settings. The package backup also preserves the application configuration and session secret.

Keep a separate copy of important backups outside the server.

## Upgrading

Check the native package repository for a newer compatible release before upgrading.

Use the existing application instance rather than removing and reinstalling it:

```bash
sudo yunohost app upgrade gibsons_broadband_monitor \
  -u https://github.com/gibbo1973/gibsons_broadband_monitor_ynh
```

Keep YunoHost's automatic upgrade safety backup enabled.

The native package is distributed independently of the official catalogue. Do not assume that every upstream application release will automatically be available as a YunoHost upgrade.

After upgrading, check that:

- The dashboard opens through HTTPS.
- YunoHost authentication works.
- Previous measurements and settings remain available.
- A manual speed test completes successfully.

A forced same-version upgrade has been successfully tested. Migration between different application versions has not yet been validated.

## Restoring a backup

Before restoring, configure the original domain in YunoHost. If the same app instance is still installed, first verify that you have a usable archive, keep a separate copy, and uninstall that instance without purging its data. Then run:

```bash
sudo yunohost backup restore BACKUP_NAME \
  --apps gibsons_broadband_monitor
```

Replace BACKUP_NAME with the actual archive name.

## Data preservation

Do not delete the application's data directory or use purge options unless you intentionally want to erase its stored data.

Normal service restarts and tested same-version upgrades preserve historical measurements, saved settings and the session secret.

Backup and restoration were also tested successfully after a complete removal of the original installation.

Multiple installations have separate application IDs, services and data directories. Use the correct instance ID when backing up, upgrading or restoring additional installations.

List installed application IDs with:

```bash
sudo yunohost app list
```

Existing Docker or Unraid data is not automatically imported into the native YunoHost installation.

## Troubleshooting

Check the application service:

```bash
sudo systemctl status gibsons_broadband_monitor
```

Inspect recent service logs:

```bash
sudo journalctl -u gibsons_broadband_monitor -n 100 --no-pager
```

If a speed test fails, retry it later. External speed-test providers can occasionally return invalid responses or become temporarily unavailable.

If dashboard access fails, check the domain, HTTPS certificate and YunoHost application permissions.

Report reproducible package problems through the native package repository. Remove credentials and other sensitive information from diagnostic logs before sharing them.

## Validation and support

Manual native testing was completed on 28 November 2026. Coverage included installation, authentication, permission restrictions, real speed tests, service restarts, backup and restoration, same-version upgrades, domain changes and multiple instances.

These results are not an official YunoHost CI certification or independent security audit.

- [Native YunoHost package](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh)
- [Validation report](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh/blob/feaf20f0b2389a156f1d8246e253225699831245/doc/VALIDATION.md)
- [Package support and issues](https://github.com/gibbo1973/gibsons_broadband_monitor_ynh/issues)
- [Official catalogue discussion](https://github.com/YunoHost/apps/pull/3741)
- [Main application repository](https://github.com/gibbo1973/gibsons-broadband-monitor)
