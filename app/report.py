"""Local, read-only provider reports from a single SQLite snapshot."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak,
)

# ReportLab ships these redistributable fonts; embed them for portable rendering.
FONT_DIR = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("GBMVera", str(FONT_DIR / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("GBMVeraBold", str(FONT_DIR / "VeraBd.ttf")))
pdfmetrics.registerFontFamily("GBMVera", normal="GBMVera", bold="GBMVeraBold", italic="GBMVera", boldItalic="GBMVeraBold")

PERIODS = {"7d": 7, "30d": 30, "90d": 90, "1y": 365, "all": None}


def iso(value):
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def window(period, start="", end="", now=None):
    """Half-open UTC windows. Custom end dates include the entire chosen day."""
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    if period == "custom":
        try:
            first = datetime.strptime(start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            last = datetime.strptime(end, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=1)
        except ValueError:
            raise ValueError("Choose valid start and end dates.") from None
        if first >= last:
            raise ValueError("The end date must be on or after the start date.")
        last = min(last, now)
        if first >= last:
            raise ValueError("Choose a period that starts before the current time.")
        return iso(first), iso(last), now
    if period not in PERIODS:
        raise ValueError("Choose a valid report period.")
    days = PERIODS[period]
    return iso(now - timedelta(days=days)) if days else None, iso(now), now


def clean(value, limit):
    # Limit input and omit XML-invalid controls; retain non-ASCII text in HTML.
    return "".join(c for c in str(value) if c in "\n\t" or ord(c) >= 32)[:limit].strip()


def collect(con, period="30d", start="", end="", now=None):
    lower, upper, generated = window(period, start, end, now)
    where = "ts < ?" + (" AND ts >= ?" if lower else "")
    args = (upper, lower) if lower else (upper,)
    # The caller starts a read transaction before this function: all tables agree.
    summary = dict(con.execute(
        "SELECT COUNT(*) attempts, SUM(status='ok') successful, SUM(status='failed') failed, "
        "MIN(ts) first_test,MAX(ts) last_test FROM speed_tests WHERE " + where, args
    ).fetchone())
    summary["successful"] = summary["successful"] or 0
    summary["failed"] = summary["failed"] or 0
    metrics = {}
    for metric in ("download", "upload", "ping", "jitter"):
        metrics[metric] = dict(con.execute(
            f"SELECT COUNT({metric}) samples,AVG({metric}) average,MIN({metric}) minimum,"
            f"MAX({metric}) maximum FROM speed_tests WHERE status='ok' AND " + where, args
        ).fetchone())
    probes = dict(con.execute(
        "SELECT COUNT(*) samples,SUM(online) online,MIN(ts) first_probe,MAX(ts) last_probe "
        "FROM probes WHERE " + where, args
    ).fetchone())
    probes["availability"] = 100 * probes["online"] / probes["samples"] if probes["samples"] else None
    results = [dict(r) for r in con.execute(
        "SELECT ts,download,upload,ping,jitter,status,server FROM speed_tests WHERE "
        + where + " ORDER BY ts DESC,id DESC LIMIT 100", args
    )]
    servers = [r[0] or "Automatic / not recorded" for r in con.execute(
        "SELECT DISTINCT server FROM speed_tests WHERE status='ok' AND "
        + where + " ORDER BY server LIMIT 20", args
    )]
    # Include incidents crossing either boundary, but not incidents merely touching it.
    outage_where = "started < ?" + (" AND (ended IS NULL OR ended > ?)" if lower else "")
    outages = []
    count, span = 0, 0
    for r in con.execute("SELECT started,ended FROM outages WHERE " + outage_where + " ORDER BY started DESC,id DESC", args):
        began = datetime.fromisoformat(r["started"])
        ended = datetime.fromisoformat(r["ended"]) if r["ended"] else generated
        clipped_start = max(began, datetime.fromisoformat(lower)) if lower else began
        clipped_end = min(ended, datetime.fromisoformat(upper))
        seconds = max(0, int((clipped_end - clipped_start).total_seconds()))
        count += 1
        span += seconds
        if len(outages) < 100:
            outages.append({"started": r["started"], "ended": r["ended"], "seconds": seconds})
    return {
        "period": period, "start": lower, "end": upper, "generated": iso(generated),
        "summary": summary, "metrics": metrics, "probes": probes, "results": results,
        "servers": servers, "outages": outages, "outage_count": count, "outage_seconds": span,
    }


def number(value, places=2):
    return f"{value:,.{places}f}" if value is not None else "No data"


def stamp(value):
    if not value:
        return "Not recorded"
    return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%d %b %Y %H:%M:%S")


def duration(seconds):
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes:02d}m {seconds:02d}s"


def pdf(data, provider="", label="", notes="", version="", demo=False):
    """English report with escaped text, repeated table headings and page numbers.

    Base PDF fonts cover Latin-1. Unsupported characters are visibly replaced
    rather than silently rendered as black boxes; the report form explains this.
    """
    out = BytesIO()
    navy, cyan = colors.HexColor("#0a1b2d"), colors.HexColor("#007c9e")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Brand", fontSize=21, leading=25, textColor=navy, spaceAfter=7))
    styles.add(ParagraphStyle(name="SmallGBM", fontSize=8, leading=11, spaceAfter=5, textColor=colors.HexColor("#405466")))
    styles.add(ParagraphStyle(name="CellGBM", fontSize=8, leading=10))
    styles.add(ParagraphStyle(name="HeadGBM", fontSize=8, leading=10, textColor=colors.white, fontName="Helvetica-Bold"))
    styles["Heading2"].textColor = cyan
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 13
    for style in styles.byName.values():
        if hasattr(style, "fontName"):
            style.fontName = "GBMVeraBold" if "Bold" in style.fontName else "GBMVera"
    story = []

    def p(text, style="BodyText"):
        # Standard PDF fonts cannot shape arbitrary scripts. Explicit ? fallback.
        safe = clean(text, 10000).encode("latin-1", "replace").decode("latin-1")
        return Paragraph(escape(safe).replace("\n", "<br/>"), styles[style])

    def add(text, style="BodyText"):
        story.append(KeepTogether([p(text, style)]))

    def table(headers, rows, widths):
        cells = [[p(h, "HeadGBM") for h in headers]]
        cells += [[p(str(c), "CellGBM") for c in row] for row in rows]
        t = Table(cells, colWidths=[w * mm for w in widths], repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f1f6f9"), colors.white]),
            ("LINEBELOW", (0, 0), (-1, 0), 1, cyan),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ]))
        story.extend([t, Spacer(1, 4 * mm)])

    icon = Path(__file__).parent / "static" / "icon.png"
    story.append(Table([[Image(str(icon), width=20*mm, height=20*mm), p("GIBSON'S\nBROADBAND MONITOR", "Brand")]], colWidths=[25*mm, 149*mm]))
    add("Broadband provider report", "Title")
    if demo:
        add("DEMONSTRATION ONLY - SYNTHETIC SAMPLE DATA", "Heading2")
    add("A summary of observations from this monitor, prepared for discussion with your broadband provider.")
    add(f"Generated: {stamp(data['generated'])} UTC  |  Monitor version: {version}", "SmallGBM")
    add(f"Requested window (UTC): {stamp(data['start']) if data['start'] else 'All retained history'} to {stamp(data['end'])} (end exclusive)", "SmallGBM")
    if provider: add(f"Provider (entered by user): {provider}")
    if label: add(f"Connection / reference (entered by user): {label}")
    add("Recorded observations", "Heading2")
    s, probes = data["summary"], data["probes"]
    table(["Measure", "Recorded value"], [
        ["Speed tests", f"{s['attempts']} attempted / {s['successful']} successful / {s['failed']} failed"],
        ["First / last speed attempt (UTC)", f"{stamp(s['first_test'])} / {stamp(s['last_test'])}"],
        ["Connectivity checks", f"{probes['samples']} recorded / {probes['online'] or 0} successful"],
        ["Successful check percentage", number(probes['availability']) + ("%" if probes['availability'] is not None else "")],
        ["First / last connectivity check (UTC)", f"{stamp(probes['first_probe'])} / {stamp(probes['last_probe'])}"],
        ["Recorded outage events overlapping window", str(data["outage_count"])],
        ["Sum of recorded event spans within window", duration(data["outage_seconds"])],
    ], [73, 101])
    add("First and last observations do not establish continuous coverage. No observations means unknown availability; missing intervals are not filled in.", "SmallGBM")
    add("Measured performance", "Heading2")
    table(["Successful tests only", "Average", "Minimum", "Maximum", "Readings"], [
        [name, number(data["metrics"][key]["average"]), number(data["metrics"][key]["minimum"]), number(data["metrics"][key]["maximum"]), str(data["metrics"][key]["samples"])]
        for key, name in [("download", "Download (Mbps)"), ("upload", "Upload (Mbps)"), ("ping", "Latency (ms)"), ("jitter", "Jitter (ms)")]
    ], [54, 32, 32, 32, 24])
    add("Statistics use all successful tests in the window, with each test weighted equally. Failed tests are counted separately and are not treated as zero speed.", "SmallGBM")
    story.append(PageBreak())
    add("How to interpret this report", "Heading2")
    add("Speed tests measure performance from the monitor's host to third-party test servers. Local network conditions, competing traffic, host load and the test server can affect results. They do not establish the line's maximum capacity or identify the party responsible for a fault.")
    add("Availability is the percentage of successful recorded HTTPS checks, not time-weighted uptime, ICMP packet loss or an SLA measurement. Two consecutive failures start an outage event; two consecutive successes close it. DNS, the host or upstream services can cause failed checks. Event spans follow detection timestamps and may include unobserved gaps while the monitor was stopped.")
    add("Outage spans are clipped to this report's window. An event without a recorded recovery is marked as such; this does not prove it remained unavailable throughout the interval. Missing history is never estimated. This report does not establish entitlement to compensation.")
    add("Test servers (up to 20 distinct names): " + ("; ".join(data["servers"]) or "No successful tests recorded."), "SmallGBM")
    if notes:
        add("User's notes (not independently verified)", "Heading2")
        add(notes)
    add("Recorded outage events", "Heading2")
    if data["outages"]:
        add(f"Showing the latest {len(data['outages'])} of {data['outage_count']} overlapping events. All event spans contribute to the summary.", "SmallGBM")
        table(["Detected start (UTC)", "Recorded recovery (UTC)", "Span in window"], [
            [stamp(r["started"]), stamp(r["ended"]) if r["ended"] else "No recovery recorded", duration(r["seconds"])]
            for r in data["outages"]
        ], [60, 65, 49])
    else:
        add("No recorded outage events overlap this window. This does not establish uninterrupted service.")
    add("Speed-test details", "Heading2")
    if data["results"]:
        add(f"Latest {len(data['results'])} of {s['attempts']} attempts in the window. All successful tests contribute to statistics. Use the dashboard's CSV export for the full retained speed history.", "SmallGBM")
        table(["Test time (UTC)", "Down Mbps", "Up Mbps", "Ping ms", "Result"], [
            [stamp(r["ts"]), number(r["download"]) if r["status"] == "ok" else "-", number(r["upload"]) if r["status"] == "ok" else "-", number(r["ping"]) if r["status"] == "ok" else "-", "OK" if r["status"] == "ok" else "Failed"]
            for r in data["results"]
        ], [58, 31, 31, 29, 25])
    else:
        add("No speed tests were recorded in this window.")

    def footer(canvas, doc):
        canvas.setTitle("Broadband provider report - Gibson's Broadband Monitor")
        canvas.setAuthor("Gibson's Broadband Monitor")
        canvas.setStrokeColor(cyan)
        canvas.line(18*mm, 16*mm, 192*mm, 16*mm)
        canvas.setFont("GBMVera", 8)
        canvas.setFillColor(navy)
        canvas.drawString(18*mm, 11*mm, "Gibson's Broadband Monitor | Local observations | UTC")
        canvas.drawRightString(192*mm, 11*mm, f"Page {doc.page}")

    if isinstance(story[-1], Spacer):
        story.pop()
    doc = SimpleDocTemplate(out, pagesize=(210*mm, 297*mm), leftMargin=18*mm, rightMargin=18*mm, topMargin=15*mm, bottomMargin=23*mm)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()
