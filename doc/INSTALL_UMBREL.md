# Install on Umbrel from Gibson's community app store

This community store is independently maintained by the app developer. It does not require official Umbrel App Store approval.

## Add the store and install

1. Sign in to your Umbrel as its owner and open **App Store**.
2. Open the App Store menu and choose **Community App Stores** (wording or menu placement can vary by umbrelOS version).
3. Add this GitHub repository URL:

   ```text
   https://github.com/gibbo1973/gibsons-broadband-monitor
   ```

4. Open **Gibson's App Store**, select **Gibson's Broadband Monitor**, and choose **Install**.
5. Launch the app from Umbrel. If the app asks for its own password after Umbrel sign-in, use the generated password shown in its Umbrel app details.

The app uses port **8766** through Umbrel's authenticated app proxy. It does not publish the internal server port directly. Keep Umbrel authentication enabled. No SSH commands, manually entered database path or separate account are needed.

## Included version and monitoring

The community package intentionally starts with the runtime-tested **v0.4.1** image, pinned by its multi-architecture digest. It provides speed tests, outage history, server traffic charts, CSV export, optional ntfy alerts and 16 interface languages. **Provider PDF reports introduced in v0.5.0 are not included in this community release.** The main application has newer releases; this platform package will be updated separately after validation.

A speed test starts shortly after installation and repeats hourly by default. Full tests consume internet data and reflect the Umbrel host and selected test server.

Network usage reads one host interface from the read-only `/proc/1/net` directory mount. Choose the interface carrying the traffic you want to measure, and allow two samples about a minute apart. Local file transfers count too; this is not an ISP billing meter or a whole-household usage total.

## History, updates and backups

Umbrel manages this app's dedicated persistent directory. The package keeps its SQLite database under `${APP_DATA_DIR}/data/monitor`, mounted at `/data`, and uses Umbrel's per-install app password and session seed.

Use Umbrel's normal stop/start and update controls. Keep the app's data and credentials when updating. Back up the app using your Umbrel version's supported backup facilities before an update or migration. Do not uninstall the app or delete its data to perform an update.

This store does not automatically move an installation from another platform. To migrate deliberately, stop the source app, back up its complete database directory and follow a supported restore process. Keep the source intact until destination history has been checked. Do not run two containers against the same SQLite files.

If you already installed the earlier submitted package, its app ID remains `gibsons-broadband-monitor`. Do not uninstall it to switch stores; back it up and confirm Umbrel recognizes the existing installation first.

## Validation and limits

The container configuration is unchanged from the package runtime-tested on **amd64 umbrelOS 2.0.1** on 28 November 2026. Testing covered fresh installation, home-screen launch, Umbrel authentication and generated app password, real scheduled/manual speed tests, traffic counters, saved settings, CSV export and a platform-managed restart. History, settings and the signed-in session survived restart. HTTPS launch through Umbrel authentication was also checked.

The community store adds discovery metadata and remote artwork. Its structure and configuration are validated separately; a fresh installation through this newly published community-store URL has not yet been tested in the Umbrel UI. arm64 and other umbrelOS releases remain untested. The image supports amd64 and arm64.

## Official catalogue status and support

Umbrel [closed the original submission #6438 on 9 December 2026](https://github.com/getumbrel/umbrel-apps/pull/6438#issuecomment-7541610525) because new app submissions are paused. The maintainer explicitly said the code had not been reviewed and recommended community distribution and an app request. This is not an official catalogue listing or an Umbrel endorsement.

[Official app request #6524](https://github.com/getumbrel/umbrel-apps/issues/6524) is open, with the developer relationship disclosed. Interested users can add a 👍 reaction to the request to express demand.

For support, [open an issue in the application repository](https://github.com/gibbo1973/gibsons-broadband-monitor/issues) and include the app/umbrelOS versions and relevant logs with passwords and private information removed.

Store format: [Umbrel's community app store template](https://github.com/getumbrel/umbrel-community-app-store).
