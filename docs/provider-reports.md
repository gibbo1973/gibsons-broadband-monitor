# Broadband provider reports

Provider reports were added in v0.5.0. They are available under Test history and in the desktop sidebar. Reports use the same dashboard password, if configured.

## Choose a period

Choose a rolling period, all retained history, or custom dates. Custom dates are UTC: the start is midnight on the first day and the end includes the entire last day, capped at report-generation time. No future observations are included. The PDF displays the exact end-exclusive window and all timestamps in UTC.

## What is counted

Each successful speed test contributes equally to average/minimum/maximum statistics. Failed attempts are counted separately, not as zero speed. A missing ping or jitter reading does not contribute to that metric; each metric displays its reading count.

Successful-check percentage divides successful recorded HTTP connectivity checks by all recorded checks in the window. It is not continuous uptime, packet loss, or an SLA calculation. Missing observations remain unknown. First/last observations describe the available history without asserting uninterrupted coverage.

An outage overlaps the period when its detected start is before the window end and its recorded recovery is after the window start (or no recovery was recorded). Durations are clipped to the requested window. The sum follows recorded event spans and may include periods when the monitor was stopped; it is not independently verified ISP downtime. No recovery recorded does not prove uninterrupted failure.

The PDF lists up to 100 recent speed attempts and 100 overlapping outage events. The summary includes all matching observations. Test-server names show up to 20 distinct names. Use Export CSV for the full retained speed history.

## Optional information and privacy

Provider name, connection reference and notes are entered by the user and marked accordingly. They are submitted to the local monitor over the same connection as the dashboard, used to generate the PDF and not written to the monitoring database. PDF responses and the form use no-store caching. Use HTTPS for remote access. Review a downloaded PDF before sharing; it contains timestamps, test-server names and any information you supplied.

## Report language

From v0.5.1, the report form and downloaded PDF support English, French, German and Spanish. Opening Provider report carries over the dashboard language when supported; other dashboard languages fall back to English. The standalone report page can also use the browser’s language preference.

Choose **Report language** before downloading. **Apply language** translates the form without generating a report and preserves your period, custom dates and optional fields. Each PDF uses the selected language for headings, explanations, table labels, missing-data messages, dates, decimal separators and page numbers. Times remain UTC and statistics use the same observations in every language. Non-English downloads include the language code in their filenames.

Provider names, connection references, test-server names and notes are not translated. Embedded fonts support Western European characters, including accents; unsupported characters appear as `?`. Keep references within the supported character set for accurate rendering.

No API keys, dashboard password, ntfy topic, raw diagnostic errors or server network-usage totals are included. Server network traffic is not a household broadband-usage meter.

## Limitations

Measured performance belongs to the monitor host and selected third-party speed-test servers. Local traffic, host load, DNS and remote services can affect observations. The report is a record to aid troubleshooting, not a certification of line speed, attribution of fault, or guarantee of compensation.

## Updating

Update the container image using your platform's usual process and keep `/data`. No report-specific database migration or additional service is required. Container builds install the pinned ReportLab dependency from requirements.txt.
