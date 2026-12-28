"""NetTruth — core speed-truth checking from DEMO speed-test data.

What this tool does:
  1. Holds a built-in DEMO list of fictional ISP plans ("ISP A",
     "ISP B", ...) with promised download/upload speeds and prices.
  2. Holds a built-in DEMO log of fictional speed-test results
     (date/time, area/street, measured download/upload, latency,
     uptime) per plan.
  3. Compares measured speed against promised speed for every test
     (percentage delivered, with a shortfall flag when measured is
     far below promised) and builds a per-plan truth report: average
     delivered vs promised, best and worst area, uptime summary,
     and a verdict — DELIVERS / UNDERDELIVERS / MISLEADING.
  4. Accepts new speed-test entries (logged in memory for the
     session) so the report can be recomputed with extra tests.

What it does NOT do: it never measures a real connection, never
contacts any ISP, and never uses live data — no such public source
exists for this. Every plan, area, street, speed and uptime figure
below is fictional DEMO data. A verdict here says nothing about
any real ISP; it only shows how truth *would* be checked from real
speed-test logs, if those logs were collected. No real ISP, company
or organisation is named anywhere in this project.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------

# A single test is flagged as a shortfall when the measured download
# is below this percentage of the promised speed, and a severe
# shortfall below the lower one.
SHORTFALL_PCT = 70.0
SEVERE_SHORTFALL_PCT = 50.0

# A plan's verdict comes from its average delivered percentage
# (measured download as a percentage of promised download):
#   >= 90%  DELIVERS
#   >= 70%  UNDERDELIVERS
#   <  70%  MISLEADING
DELIVERS_PCT = 90.0
UNDERDELIVERS_PCT = 70.0


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Plan:
    """One fictional ISP plan in the DEMO data set.

    All fields are invented for demonstration only. The plan labels
    ("ISP A", "ISP B", ...) are generic placeholders and do not
    refer to any real ISP, company or organisation.
    """

    code: str  # generic plan label, e.g. "ISP A" (DEMO)
    name: str  # plan name, e.g. "Home 50" (DEMO)
    promised_down_mbps: float  # advertised download speed, Mbps (DEMO)
    promised_up_mbps: float  # advertised upload speed, Mbps (DEMO)
    price_ngn: int  # monthly price in naira (DEMO)


@dataclass
class SpeedTest:
    """One fictional speed-test result in the DEMO log.

    All fields are invented for demonstration only. The area and
    street names are fictional and do not refer to any real place's
    actual coverage.
    """

    plan_code: str  # which DEMO plan was tested, e.g. "ISP A"
    area: str  # fictional area/street, e.g. "Town Centre" (DEMO)
    when: str  # date/time of the test, e.g. "2026-12-20 09:14 WAT" (DEMO)
    measured_down_mbps: float  # measured download speed, Mbps (DEMO)
    measured_up_mbps: float  # measured upload speed, Mbps (DEMO)
    latency_ms: float  # round-trip latency, milliseconds (DEMO)
    uptime_pct: float  # uptime over the test window, % (DEMO)


@dataclass
class TestComparison:
    """One test compared against its plan's promise."""

    test: SpeedTest
    plan: Plan
    down_delivered_pct: float  # measured down as % of promised down
    up_delivered_pct: float  # measured up as % of promised up
    shortfall: str | None  # None | "SHORTFALL" | "SEVERE SHORTFALL"


@dataclass
class PlanReport:
    """The full truth report for one DEMO plan."""

    plan: Plan
    tests: list[SpeedTest]
    comparisons: list[TestComparison] = field(default_factory=list)
    avg_down_mbps: float = 0.0
    avg_up_mbps: float = 0.0
    avg_down_delivered_pct: float = 0.0
    avg_up_delivered_pct: float = 0.0
    avg_latency_ms: float = 0.0
    avg_uptime_pct: float = 0.0
    min_uptime_pct: float = 0.0
    best_area: str = ""
    best_area_pct: float = 0.0
    worst_area: str = ""
    worst_area_pct: float = 0.0
    shortfall_count: int = 0
    severe_shortfall_count: int = 0
    verdict: str = "MISLEADING"  # DELIVERS / UNDERDELIVERS / MISLEADING
    findings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# DEMO plans (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional ISP plans and prices for demonstration
# only. ***
# These plans, speeds and prices do not exist. They were invented so
# the comparison and verdict logic can be demonstrated and tested
# without claiming anything about any real ISP. No real ISP, company
# or organisation is named anywhere.

DEMO_PLANS: list[Plan] = [
    Plan(code="ISP A", name="Home 50", promised_down_mbps=50.0,
         promised_up_mbps=25.0, price_ngn=15000),
    Plan(code="ISP B", name="Home 100", promised_down_mbps=100.0,
         promised_up_mbps=50.0, price_ngn=25000),
    Plan(code="ISP C", name="Basic 25", promised_down_mbps=25.0,
         promised_up_mbps=10.0, price_ngn=8000),
    Plan(code="ISP D", name="Pro 200", promised_down_mbps=200.0,
         promised_up_mbps=100.0, price_ngn=50000),
]


# ---------------------------------------------------------------------------
# DEMO speed-test log (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional speed-test results for demonstration
# only. ***
# These tests were never run on a real connection. They were invented
# so the truth-checking logic can be demonstrated and tested. No real
# ISP, area or street's actual coverage is described here.

DEMO_TESTS: list[SpeedTest] = [
    # ISP A — promised 50/25 Mbps. Delivers close to the promise.
    SpeedTest("ISP A", "Town Centre", "2026-12-20 09:14 WAT",
              48.0, 24.0, 12.0, 99.9),
    SpeedTest("ISP A", "New Layout", "2026-12-20 19:42 WAT",
              46.0, 23.0, 18.0, 99.5),
    SpeedTest("ISP A", "University Road", "2026-12-21 08:05 WAT",
              52.0, 26.0, 10.0, 100.0),
    SpeedTest("ISP A", "GRA", "2026-12-21 20:31 WAT",
              44.0, 22.0, 22.0, 98.8),
    # ISP B — promised 100/50 Mbps. Consistently below the promise.
    SpeedTest("ISP B", "Town Centre", "2026-12-20 09:20 WAT",
              78.0, 40.0, 15.0, 99.2),
    SpeedTest("ISP B", "New Layout", "2026-12-20 19:55 WAT",
              72.0, 36.0, 20.0, 98.5),
    SpeedTest("ISP B", "GRA", "2026-12-21 08:12 WAT",
              81.0, 42.0, 14.0, 99.0),
    SpeedTest("ISP B", "Market Road", "2026-12-21 20:40 WAT",
              65.0, 30.0, 28.0, 97.8),
    # ISP C — promised 25/10 Mbps. Delivers less than half of it.
    SpeedTest("ISP C", "Town Centre", "2026-12-20 09:33 WAT",
              9.0, 4.0, 45.0, 95.0),
    SpeedTest("ISP C", "New Layout", "2026-12-20 20:02 WAT",
              12.0, 5.0, 38.0, 96.5),
    SpeedTest("ISP C", "Market Road", "2026-12-21 08:19 WAT",
              8.0, 3.0, 60.0, 92.0),
    SpeedTest("ISP C", "University Road", "2026-12-21 20:47 WAT",
              14.0, 6.0, 30.0, 97.2),
    # ISP D — promised 200/100 Mbps. Delivers close to the promise.
    SpeedTest("ISP D", "GRA", "2026-12-20 09:41 WAT",
              185.0, 90.0, 8.0, 99.8),
    SpeedTest("ISP D", "Town Centre", "2026-12-21 08:26 WAT",
              192.0, 95.0, 9.0, 99.9),
    SpeedTest("ISP D", "New Layout", "2026-12-21 20:55 WAT",
              178.0, 88.0, 12.0, 99.4),
]


def list_plans() -> list[str]:
    """Return the plan codes in the DEMO data set."""
    return [plan.code for plan in DEMO_PLANS]


def lookup_plan(value: str | None) -> Plan | None:
    """Find a DEMO plan by code or plan name.

    Matching is case-insensitive and ignores surrounding whitespace.
    Returns None for empty input or no match — a miss means "not in
    this small DEMO list", not "this ISP does not exist".
    """
    cleaned = str(value or "").strip().lower()
    if not cleaned:
        return None
    for plan in DEMO_PLANS:
        if plan.code.lower() == cleaned or plan.name.lower() == cleaned:
            return plan
    return None


def tests_for_plan(plan_code: str,
                   tests: list[SpeedTest] | None = None) -> list[SpeedTest]:
    """Return the log entries for one plan (DEMO log by default)."""
    source = DEMO_TESTS if tests is None else tests
    return [t for t in source if t.plan_code == plan_code]


# ---------------------------------------------------------------------------
# Comparison — measured vs promised
# ---------------------------------------------------------------------------


def delivered_pct(measured: float, promised: float) -> float:
    """Measured speed as a percentage of the promised speed.

    Returns 0.0 for a promised speed of zero or less (a promise of
    nothing cannot be measured against). Negative measurements are
    treated as zero.
    """
    promised = float(promised)
    if promised <= 0:
        return 0.0
    return max(0.0, float(measured)) / promised * 100.0


def shortfall_flag(measured: float, promised: float) -> str | None:
    """Flag a single test whose measured download is far below promise.

    Returns "SEVERE SHORTFALL" below 50% delivered, "SHORTFALL"
    below 70%, and None at 70% or above.
    """
    pct = delivered_pct(measured, promised)
    if pct < SEVERE_SHORTFALL_PCT:
        return "SEVERE SHORTFALL"
    if pct < SHORTFALL_PCT:
        return "SHORTFALL"
    return None


def compare_test(test: SpeedTest, plan: Plan | None = None) -> TestComparison:
    """Compare one speed test against its plan's promised speeds."""
    plan = plan or lookup_plan(test.plan_code)
    if plan is None:
        raise ValueError(f"Unknown plan code: {test.plan_code!r}")
    down_pct = delivered_pct(test.measured_down_mbps,
                             plan.promised_down_mbps)
    up_pct = delivered_pct(test.measured_up_mbps, plan.promised_up_mbps)
    return TestComparison(
        test=test,
        plan=plan,
        down_delivered_pct=down_pct,
        up_delivered_pct=up_pct,
        shortfall=shortfall_flag(test.measured_down_mbps,
                                 plan.promised_down_mbps),
    )


# ---------------------------------------------------------------------------
# Logging a new test (in-memory, for the session)
# ---------------------------------------------------------------------------


def log_test(tests: list[SpeedTest], plan_code: str, area: str,
             when: str, measured_down_mbps: float,
             measured_up_mbps: float, latency_ms: float,
             uptime_pct: float) -> SpeedTest:
    """Append a new speed-test entry to a log list and return it.

    Raises ValueError for an unknown plan code, a blank area, or a
    negative measurement. Uptime is clamped to 0-100%.
    """
    plan = lookup_plan(plan_code)
    if plan is None:
        raise ValueError(f"Unknown plan code: {plan_code!r}")
    area = str(area or "").strip()
    if not area:
        raise ValueError("Area/street must not be blank.")
    for label, value in (
        ("measured download", measured_down_mbps),
        ("measured upload", measured_up_mbps),
        ("latency", latency_ms),
    ):
        if float(value) < 0:
            raise ValueError(f"{label} cannot be negative: {value!r}")
    entry = SpeedTest(
        plan_code=plan.code,
        area=area,
        when=str(when or "").strip() or "not recorded",
        measured_down_mbps=float(measured_down_mbps),
        measured_up_mbps=float(measured_up_mbps),
        latency_ms=float(latency_ms),
        uptime_pct=min(100.0, max(0.0, float(uptime_pct))),
    )
    tests.append(entry)
    return entry


# ---------------------------------------------------------------------------
# Per-plan truth report
# ---------------------------------------------------------------------------


def _verdict(avg_delivered_pct: float) -> str:
    if avg_delivered_pct >= DELIVERS_PCT:
        return "DELIVERS"
    if avg_delivered_pct >= UNDERDELIVERS_PCT:
        return "UNDERDELIVERS"
    return "MISLEADING"


def plan_report(plan_code: str,
                tests: list[SpeedTest] | None = None) -> PlanReport | None:
    """Build the truth report for one DEMO plan.

    Returns None if the plan code is unknown or the plan has no
    tests in the log.
    """
    plan = lookup_plan(plan_code)
    if plan is None:
        return None
    plan_tests = tests_for_plan(plan.code, tests)
    if not plan_tests:
        return None

    comparisons = [compare_test(t, plan) for t in plan_tests]
    n = len(plan_tests)
    avg_down = sum(t.measured_down_mbps for t in plan_tests) / n
    avg_up = sum(t.measured_up_mbps for t in plan_tests) / n
    avg_down_pct = sum(c.down_delivered_pct for c in comparisons) / n
    avg_up_pct = sum(c.up_delivered_pct for c in comparisons) / n
    avg_latency = sum(t.latency_ms for t in plan_tests) / n
    avg_uptime = sum(t.uptime_pct for t in plan_tests) / n
    min_uptime = min(t.uptime_pct for t in plan_tests)

    # Best and worst area, by average delivered download in that area.
    by_area: dict[str, list[float]] = {}
    for comparison in comparisons:
        by_area.setdefault(comparison.test.area, []).append(
            comparison.down_delivered_pct)
    area_avg = {area: sum(pcts) / len(pcts)
                for area, pcts in by_area.items()}
    best_area = max(area_avg, key=lambda a: (area_avg[a], a))
    worst_area = min(area_avg, key=lambda a: (area_avg[a], a))

    shortfalls = sum(1 for c in comparisons if c.shortfall == "SHORTFALL")
    severe = sum(1 for c in comparisons
                 if c.shortfall == "SEVERE SHORTFALL")
    verdict = _verdict(avg_down_pct)

    findings = _findings(plan, avg_down, avg_up, avg_down_pct, avg_up_pct,
                         avg_latency, avg_uptime, min_uptime, best_area,
                         area_avg[best_area], worst_area,
                         area_avg[worst_area], n, shortfalls, severe,
                         verdict)
    return PlanReport(
        plan=plan,
        tests=plan_tests,
        comparisons=comparisons,
        avg_down_mbps=avg_down,
        avg_up_mbps=avg_up,
        avg_down_delivered_pct=avg_down_pct,
        avg_up_delivered_pct=avg_up_pct,
        avg_latency_ms=avg_latency,
        avg_uptime_pct=avg_uptime,
        min_uptime_pct=min_uptime,
        best_area=best_area,
        best_area_pct=area_avg[best_area],
        worst_area=worst_area,
        worst_area_pct=area_avg[worst_area],
        shortfall_count=shortfalls,
        severe_shortfall_count=severe,
        verdict=verdict,
        findings=findings,
    )


def _findings(plan: Plan, avg_down: float, avg_up: float,
              avg_down_pct: float, avg_up_pct: float, avg_latency: float,
              avg_uptime: float, min_uptime: float, best_area: str,
              best_pct: float, worst_area: str, worst_pct: float, n: int,
              shortfalls: int, severe: int, verdict: str) -> list[str]:
    """Plain-English findings explaining the report's numbers."""
    findings = [
        f"Across {n} DEMO test(s), {plan.code} ({plan.name}) delivered "
        f"an average of {avg_down:.1f} Mbps down / {avg_up:.1f} Mbps up "
        f"against a promise of {plan.promised_down_mbps:.0f} / "
        f"{plan.promised_up_mbps:.0f} Mbps — that is "
        f"{avg_down_pct:.1f}% of the promised download and "
        f"{avg_up_pct:.1f}% of the promised upload (DEMO data).",
        f"Best area: {best_area} at {best_pct:.1f}% of promised "
        f"download; worst area: {worst_area} at {worst_pct:.1f}% — a "
        f"gap of {best_pct - worst_pct:.1f} points between streets "
        "(DEMO data).",
        f"Average latency {avg_latency:.1f} ms; average uptime "
        f"{avg_uptime:.2f}%, lowest single test {min_uptime:.1f}% "
        "(DEMO data).",
    ]
    if severe:
        findings.append(
            f"{severe} of {n} test(s) delivered under half the promised "
            "download — a SEVERE SHORTFALL. At that level the plan "
            "cannot do what it is sold to do (DEMO data).")
    elif shortfalls:
        findings.append(
            f"{shortfalls} of {n} test(s) fell below 70% of the promised "
            "download — a SHORTFALL, not a one-off dip (DEMO data).")
    else:
        findings.append(
            f"No test fell below 70% of the promised download — "
            "delivery was consistent across the DEMO log.")
    if verdict == "DELIVERS":
        findings.append(
            f"Verdict DELIVERS: on average this plan gives you "
            f"{avg_down_pct:.1f}% of what it promises, which is within "
            "the range a buyer can reasonably expect (DEMO data).")
    elif verdict == "UNDERDELIVERS":
        findings.append(
            f"Verdict UNDERDELIVERS: on average this plan gives you "
            f"only {avg_down_pct:.1f}% of what it promises — usable, "
            "but you are paying for speed you do not get (DEMO data).")
    else:
        findings.append(
            f"Verdict MISLEADING: on average this plan gives you only "
            f"{avg_down_pct:.1f}% of what it promises. The advertised "
            "speed does not match what the DEMO tests measured — "
            "do not buy this plan on its headline speed (DEMO data).")
    findings.append(
        "This verdict comes from fictional DEMO data — it says nothing "
        "about any real ISP. A real verdict needs real speed tests, "
        "run at different times of day, on the connection itself.")
    return findings


def rank_plans(tests: list[SpeedTest] | None = None) -> list[PlanReport]:
    """Build a truth report for every DEMO plan, best delivery first.

    Ties are broken by plan code so the order is stable.
    """
    reports = [plan_report(plan.code, tests) for plan in DEMO_PLANS]
    reports = [r for r in reports if r is not None]
    return sorted(reports, key=lambda r: (-r.avg_down_delivered_pct,
                                           r.plan.code))
