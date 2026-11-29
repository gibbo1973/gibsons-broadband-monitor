# Product walkthroughs

[Watch the narrated demo on YouTube](https://youtu.be/gEYj44pg4nI)

The narrated version runs approximately 56 seconds and uses AI-generated narration with HeyGen's Joanna voice. Its six scenes follow the spoken sections. It uses the same labelled synthetic dashboard and report examples described below.

## Original silent 60-second walkthrough

[Download / play the MP4](gibsons-broadband-monitor-demo.mp4)

A 1920 × 1080, 60-second captioned visual walkthrough. It has no soundtrack and uses screenshots of the actual v0.5.0 dashboard and report form. Every scene is marked as synthetic sample data. No private monitor history, network addresses or real provider-account details are used.

## Scenes

- 00:00–00:10: Gibson's branding and the purpose of the monitor.
- 00:10–00:20: Dashboard readings, local history and connection checks.
- 00:20–00:30: Speed history and a synthetic evening-slowdown pattern.
- 00:30–00:40: Recorded outages and recovery times.
- 00:40–00:50: Choose a report period and add optional provider notes.
- 00:50–01:00: Provider PDF summary and the project address.

[Sample PDF](provider-report-sample.pdf) · [Overview](overview.png) · [Speed graph](speed-history.png) · [History](history.png) · [Outages](outages.png) · [Report form](report.png)

## Reproduce the dashboard example

From the repository root, install requirements.txt and run:

```sh
python scripts/run-demo.py --data-dir /tmp/gibsons-demo-new --port 8876
```

Open http://127.0.0.1:8876. Use a fresh data directory. This script refuses to overwrite an existing database, disables scheduled tests and notification delivery, and blocks state-changing dashboard actions. The report is generated locally and also labelled as synthetic data. Stop the process to close the demo.

The walkthrough illustrates the interface and a sample dataset; it does not demonstrate benchmark accuracy, ISP fault or continuous monitoring coverage. Reports are currently in English.
