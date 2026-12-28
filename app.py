"""Web UI for NetTruth (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8021
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
ISP plans and speed-test results are fictional DEMO data — this
tool does not measure any real connection and says nothing about
any real ISP. Tests logged through the form are kept in memory
for this session only.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    DEMO_PLANS,
    DEMO_TESTS,
    compare_test,
    log_test,
    lookup_plan,
    plan_report,
    rank_plans,
)

# A session copy of the DEMO log; the form appends to this, never to
# the built-in DEMO data itself.
SESSION_TESTS = list(DEMO_TESTS)

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>NetTruth — speed truth-checker</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
select, input[type=text], input[type=number] {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #999; padding: 0.4em 0.6em; text-align: left; }}
th {{ background: #eee; }}
.bar {{ background: #ddd; height: 1.1em; width: 100%; }}
.bar > div {{ background: #2a7f2a; height: 1.1em; }}
.bar.low > div {{ background: #b3261e; }}
.bar.mid > div {{ background: #c77d00; }}
.verdict-delivers {{ color: #2a7f2a; font-weight: bold; }}
.verdict-underdelivers {{ color: #c77d00; font-weight: bold; }}
.verdict-misleading {{ color: #b3261e; font-weight: bold; }}
</style></head>
<body>
<h1>NetTruth</h1>
<p>ISPs advertise 100 Mbps and deliver 5. NetTruth compares measured
speed against promised speed, plan by plan and street by street, so
you can see what a plan actually delivers before you pay for it.</p>
<p class="demo"><b>DEMO DATA:</b> every ISP plan, price, area and
speed-test result below is fictional, invented for demonstration
only. This tool does <b>not</b> measure your real connection, uses
no live data source, and says <b>nothing</b> about any real ISP.
No real ISP, company or organisation is named anywhere — the plans
are generic "ISP A", "ISP B" and so on. It only shows how truth
<i>would</i> be checked from real speed-test logs.</p>
<p><a href="/">All plans — ranked</a></p>
{result}
<hr>
<h2>Log a speed test (DEMO log — this session only)</h2>
<p>Log a test you ran yourself and see it compared against the
plan's promise at once. Nothing is sent anywhere; the entry lives
only in this server's memory until it stops.</p>
<form method="post" action="/">
  <label>Plan
    <select name="plan">
      {plan_options}
    </select></label>
  <label>Area / street
    <input type="text" name="area" placeholder="e.g. Town Centre"></label>
  <label>Measured download (Mbps)
    <input type="number" step="0.1" min="0" name="down" required></label>
  <label>Measured upload (Mbps)
    <input type="number" step="0.1" min="0" name="up" required></label>
  <label>Latency (ms)
    <input type="number" step="0.1" min="0" name="latency" required></label>
  <label>Uptime (%)
    <input type="number" step="0.1" min="0" max="100" name="uptime"
           required></label>
  <button type="submit">Log test and compare</button>
</form>
</body></html>
"""

RANKED_HTML = """<h2>Delivered vs promised, by plan — ranked best first
(DEMO data)</h2>
<table>
<tr><th>#</th><th>Plan</th><th>Promised</th><th>Avg measured</th>
<th>Delivered</th><th>Uptime</th><th>Verdict</th></tr>
{rows}
</table>
<ul>{links}</ul>
"""

DETAIL_HTML = """<h2>{code} — {name} (DEMO data)</h2>
<p>Promised: {promised_down:.0f} Mbps down / {promised_up:.0f} Mbps up
&middot; ₦{price:,}/month (DEMO price)</p>
<p class="verdict-{verdict_class}">Verdict: {verdict} —
{avg_down_pct:.1f}% of promised download delivered on average</p>
<p>Delivered vs promised (download):</p>
<div class="bar {bar_class}"><div style="width: {bar_width:.1f}%"></div></div>
<p>{avg_down:.1f} Mbps measured on average against
{promised_down:.0f} Mbps promised.</p>
<p>Average measured: {avg_down:.1f} Mbps down / {avg_up:.1f} Mbps up
&middot; Average delivered: {avg_down_pct:.1f}% down /
{avg_up_pct:.1f}% up &middot; Average latency: {latency:.1f} ms</p>
<p>Uptime: {avg_uptime:.2f}% average, {min_uptime:.1f}% lowest single
test &middot; Best area: {best_area} ({best_pct:.1f}%) &middot;
Worst area: {worst_area} ({worst_pct:.1f}%)</p>
<p>Shortfalls: {shortfalls} shortfall(s),
{severe} severe shortfall(s) out of {n} test(s).</p>
<h3>Tests</h3>
<table>
<tr><th>When</th><th>Area</th><th>Measured</th><th>Latency</th>
<th>Uptime</th><th>Delivered</th><th>Flag</th></tr>
{test_rows}
</table>
<h3>Findings</h3>
<ul>{findings}</ul>
"""

LOGGED_HTML = """<h2>Test logged (DEMO log — this session only)</h2>
<p>{area}: {down:.1f} Mbps down / {up:.1f} Mbps up, {latency:.0f} ms,
uptime {uptime:.1f}% — that is {pct:.1f}% of {code}'s promised
{promised:.0f} Mbps download{flag}.</p>
<p><a href="/?plan={code_q}">See {code}'s updated truth report</a></p>
"""

UNKNOWN_HTML = """<p><b>Unknown plan:</b> {value}</p>
<p>Pick a plan from the list above.</p>
"""


def _verdict_class(verdict: str) -> str:
    return verdict.lower()


def _bar_class(pct: float) -> str:
    if pct >= 90:
        return ""
    if pct >= 70:
        return "mid"
    return "low"


def _plan_options(selected: str = "") -> str:
    rows = []
    for plan in DEMO_PLANS:
        sel = " selected" if plan.code == selected else ""
        rows.append(
            f'<option value="{html.escape(plan.code)}"{sel}>'
            f"{html.escape(plan.code)} ({html.escape(plan.name)}) — "
            f"promised {plan.promised_down_mbps:.0f} Mbps"
            "</option>"
        )
    return "\n".join(rows)


def _render_ranked() -> str:
    reports = rank_plans(SESSION_TESTS)
    rows = "".join(
        f"<tr><td>{i}</td><td>{html.escape(r.plan.code)} "
        f"({html.escape(r.plan.name)})</td>"
        f"<td>{r.plan.promised_down_mbps:.0f} Mbps</td>"
        f"<td>{r.avg_down_mbps:.1f} Mbps</td>"
        f"<td><div class=\"bar {_bar_class(r.avg_down_delivered_pct)}\">"
        f"<div style=\"width: {min(100.0, r.avg_down_delivered_pct):.1f}%\">"
        f"</div></div>{r.avg_down_delivered_pct:.1f}%</td>"
        f"<td>{r.avg_uptime_pct:.2f}%</td>"
        f"<td class=\"verdict-{_verdict_class(r.verdict)}\">"
        f"{html.escape(r.verdict)}</td></tr>"
        for i, r in enumerate(reports, start=1)
    )
    links = "".join(
        f'<li><a href="/?plan={urllib.parse.quote(r.plan.code)}">'
        f"{html.escape(r.plan.code)} — {html.escape(r.verdict)} "
        f"({r.avg_down_delivered_pct:.1f}% delivered)</a></li>"
        for r in reports
    )
    return RANKED_HTML.format(rows=rows, links=links)


def _render_detail(report) -> str:
    plan = report.plan
    test_rows = "".join(
        f"<tr><td>{html.escape(c.test.when)}</td>"
        f"<td>{html.escape(c.test.area)}</td>"
        f"<td>{c.test.measured_down_mbps:.0f}/"
        f"{c.test.measured_up_mbps:.0f} Mbps</td>"
        f"<td>{c.test.latency_ms:.0f} ms</td>"
        f"<td>{c.test.uptime_pct:.1f}%</td>"
        f"<td>{c.down_delivered_pct:.1f}%</td>"
        f"<td>{html.escape(c.shortfall or '—')}</td></tr>"
        for c in report.comparisons
    )
    findings = "".join(
        f"<li>{html.escape(f)}</li>" for f in report.findings)
    return DETAIL_HTML.format(
        code=html.escape(plan.code),
        name=html.escape(plan.name),
        promised_down=plan.promised_down_mbps,
        promised_up=plan.promised_up_mbps,
        price=plan.price_ngn,
        verdict=html.escape(report.verdict),
        verdict_class=_verdict_class(report.verdict),
        avg_down_pct=report.avg_down_delivered_pct,
        bar_class=_bar_class(report.avg_down_delivered_pct),
        bar_width=min(100.0, report.avg_down_delivered_pct),
        avg_down=report.avg_down_mbps,
        avg_up=report.avg_up_mbps,
        avg_up_pct=report.avg_up_delivered_pct,
        latency=report.avg_latency_ms,
        avg_uptime=report.avg_uptime_pct,
        min_uptime=report.min_uptime_pct,
        best_area=html.escape(report.best_area),
        best_pct=report.best_area_pct,
        worst_area=html.escape(report.worst_area),
        worst_pct=report.worst_area_pct,
        shortfalls=report.shortfall_count,
        severe=report.severe_shortfall_count,
        n=len(report.tests),
        test_rows=test_rows,
        findings=findings,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, result: str = "") -> str:
        return FORM_HTML.format(
            plan_options=_plan_options(),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        plan_code = query.get("plan", [""])[0].strip()
        if not plan_code:
            self._send(self._page(result=_render_ranked()))
            return
        report = plan_report(plan_code, SESSION_TESTS)
        if report is None:
            self._send(self._page(
                result=UNKNOWN_HTML.format(value=html.escape(plan_code))))
            return
        self._send(self._page(result=_render_detail(report)))

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        def get_float(name: str) -> float:
            try:
                return float(get(name))
            except ValueError:
                return -1.0

        code = get("plan")
        area = get("area")
        down = get_float("down")
        up = get_float("up")
        latency = get_float("latency")
        uptime = get_float("uptime")
        when = datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            entry = log_test(SESSION_TESTS, code, area, when,
                             down, up, latency, uptime)
        except ValueError as exc:
            self._send(self._page(
                result=f"<p><b>Could not log the test:</b> "
                       f"{html.escape(str(exc))}</p>"))
            return
        plan = lookup_plan(code)
        comparison = compare_test(entry, plan)
        flag = (f" — {comparison.shortfall}"
                if comparison.shortfall else " — no shortfall")
        result = LOGGED_HTML.format(
            area=html.escape(entry.area),
            down=entry.measured_down_mbps,
            up=entry.measured_up_mbps,
            latency=entry.latency_ms,
            uptime=entry.uptime_pct,
            pct=comparison.down_delivered_pct,
            code=html.escape(plan.code),
            promised=plan.promised_down_mbps,
            flag=html.escape(flag),
            code_q=urllib.parse.quote(plan.code),
        )
        self._send(self._page(result=result + _render_detail(
            plan_report(plan.code, SESSION_TESTS))))


def main() -> None:
    parser = argparse.ArgumentParser(description="NetTruth web UI")
    parser.add_argument("--port", type=int, default=8021)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
