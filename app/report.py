"""Local, read-only provider reports from a single SQLite snapshot."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from functools import partial
from .report_i18n import translate, validate_language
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


def number(value, places=2, language="en"):
    if value is None:
        return translate("No data", language)
    formatted = f"{value:,.{places}f}"
    if language != "en":
        separator = " " if language == "fr" else "."
        formatted = formatted.replace(",", "GROUP").replace(".", ",").replace("GROUP", separator)
    return formatted


def stamp(value, language="en"):
    if not value:
        return translate("Not recorded", language)
    moment = datetime.fromisoformat(value).astimezone(timezone.utc)
    pattern = "%d.%m.%Y %H:%M:%S" if language == "de" else "%d/%m/%Y %H:%M:%S"
    if language == "en":
        months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
        return moment.strftime("%d ") + months[moment.month - 1] + moment.strftime(" %Y %H:%M:%S")
    return moment.strftime(pattern)


def duration(seconds):
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes:02d}m {seconds:02d}s"


def pdf(data, provider="", label="", notes="", version="", demo=False, language="en"):
    """Localized report from unchanged observations; user-entered text stays verbatim.

    Embedded fonts cover Western European text. Other unsupported glyphs are
    visibly replaced with ? rather than silently rendered as empty boxes.
    """
    validate_language(language)
    tr = partial(translate, language=language)
    num = partial(number, language=language)
    date = partial(stamp, language=language)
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
        glyphs = pdfmetrics.getFont("GBMVera").face.charWidths
        safe = "".join(c if c in "\n\t" or ord(c) in glyphs else "?" for c in clean(text, 10000))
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
    add(tr('Broadband provider report'), "Title")
    if demo:
        add(tr('DEMONSTRATION ONLY - SYNTHETIC SAMPLE DATA'), "Heading2")
    add(tr('A summary of observations from this monitor, prepared for discussion with your broadband provider.'))
    add(tr("Generated: {generated} UTC  |  Monitor version: {version}", generated=date(data['generated']), version=version), "SmallGBM")
    add(tr("Requested window (UTC): {start} to {end} (end exclusive)", start=date(data['start']) if data['start'] else tr('All retained history'), end=date(data['end'])), "SmallGBM")
    if provider: add(tr("Provider (entered by user): {provider}", provider=provider))
    if label: add(tr("Connection / reference (entered by user): {label}", label=label))
    add(tr('Recorded observations'), "Heading2")
    s, probes = data["summary"], data["probes"]
    table([tr('Measure'), tr('Recorded value')], [
        [tr('Speed tests'), tr("{attempts} attempted / {successful} successful / {failed} failed", attempts=s['attempts'], successful=s['successful'], failed=s['failed'])],
        [tr('First / last speed attempt (UTC)'), f"{date(s['first_test'])} / {date(s['last_test'])}"],
        [tr('Connectivity checks'), tr("{samples} recorded / {online} successful", samples=probes['samples'], online=probes['online'] or 0)],
        [tr('Successful check percentage'), num(probes['availability']) + ("%" if probes['availability'] is not None else "")],
        [tr('First / last connectivity check (UTC)'), f"{date(probes['first_probe'])} / {date(probes['last_probe'])}"],
        [tr('Recorded outage events overlapping window'), str(data["outage_count"])],
        [tr('Sum of recorded event spans within window'), duration(data["outage_seconds"])],
    ], [73, 101])
    add(tr('First and last observations do not establish continuous coverage. No observations means unknown availability; missing intervals are not filled in.'), "SmallGBM")
    add(tr('Measured performance'), "Heading2")
    table([tr('Successful tests only'), tr('Average'), tr('Minimum'), tr('Maximum'), tr('Readings')], [
        [name, num(data["metrics"][key]["average"]), num(data["metrics"][key]["minimum"]), num(data["metrics"][key]["maximum"]), str(data["metrics"][key]["samples"])]
        for key, name in [("download", tr('Download (Mbps)')), ("upload", tr('Upload (Mbps)')), ("ping", tr('Latency (ms)')), ("jitter", tr('Jitter (ms)'))]
    ], [54, 32, 32, 32, 24])
    add(tr('Statistics use all successful tests in the window, with each test weighted equally. Failed tests are counted separately and are not treated as zero speed.'), "SmallGBM")
    story.append(PageBreak())
    add(tr('How to interpret this report'), "Heading2")
    add(tr("Speed tests measure performance from the monitor's host to third-party test servers. Local network conditions, competing traffic, host load and the test server can affect results. They do not establish the line's maximum capacity or identify the party responsible for a fault."))
    add(tr('Availability is the percentage of successful recorded HTTPS checks, not time-weighted uptime, ICMP packet loss or an SLA measurement. Two consecutive failures start an outage event; two consecutive successes close it. DNS, the host or upstream services can cause failed checks. Event spans follow detection timestamps and may include unobserved gaps while the monitor was stopped.'))
    add(tr("Outage spans are clipped to this report's window. An event without a recorded recovery is marked as such; this does not prove it remained unavailable throughout the interval. Missing history is never estimated. This report does not establish entitlement to compensation."))
    add(tr("Test servers (up to 20 distinct names): {servers}", servers="; ".join(tr("Automatic / not recorded") if name == "Automatic / not recorded" else name for name in data["servers"]) or tr("No successful tests recorded.")), "SmallGBM")
    if notes:
        add(tr("User's notes (not independently verified)"), "Heading2")
        add(notes)
    add(tr('Recorded outage events'), "Heading2")
    if data["outages"]:
        add(tr("Showing the latest {shown} of {count} overlapping events. All event spans contribute to the summary.", shown=len(data['outages']), count=data['outage_count']), "SmallGBM")
        table([tr('Detected start (UTC)'), tr('Recorded recovery (UTC)'), tr('Span in window')], [
            [date(r["started"]), date(r["ended"]) if r["ended"] else tr('No recovery recorded'), duration(r["seconds"])]
            for r in data["outages"]
        ], [60, 65, 49])
    else:
        add(tr('No recorded outage events overlap this window. This does not establish uninterrupted service.'))
    add(tr('Speed-test details'), "Heading2")
    if data["results"]:
        add(tr("Latest {shown} of {attempts} attempts in the window. All successful tests contribute to statistics. Use the dashboard's CSV export for the full retained speed history.", shown=len(data['results']), attempts=s['attempts']), "SmallGBM")
        table([tr('Test time (UTC)'), tr('Down Mbps'), tr('Up Mbps'), tr('Ping ms'), tr('Result')], [
            [date(r["ts"]), num(r["download"]) if r["status"] == "ok" else "-", num(r["upload"]) if r["status"] == "ok" else "-", num(r["ping"]) if r["status"] == "ok" else "-", tr('OK') if r["status"] == "ok" else tr('Failed')]
            for r in data["results"]
        ], [58, 31, 31, 29, 25])
    else:
        add(tr('No speed tests were recorded in this window.'))

    def footer(canvas, doc):
        canvas.setTitle(tr("Broadband provider report") + " - Gibson's Broadband Monitor")
        canvas.setAuthor("Gibson's Broadband Monitor")
        canvas.setStrokeColor(cyan)
        canvas.line(18*mm, 16*mm, 192*mm, 16*mm)
        canvas.setFont("GBMVera", 8)
        canvas.setFillColor(navy)
        canvas.drawString(18*mm, 11*mm, "Gibson's Broadband Monitor | " + tr("Local observations") + " | UTC")
        canvas.drawRightString(192*mm, 11*mm, tr("Page {page}", page=doc.page))

    if isinstance(story[-1], Spacer):
        story.pop()
    doc = SimpleDocTemplate(out, pagesize=(210*mm, 297*mm), leftMargin=18*mm, rightMargin=18*mm, topMargin=15*mm, bottomMargin=23*mm, lang=language)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()
