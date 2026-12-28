"""Command-line interface for NetTruth.

Usage:
    python cli.py --example
    python cli.py --plan "ISP A"
    python cli.py --plan all
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All ISP plans and speed-test results are fictional DEMO data. This
tool does not measure any real connection and says nothing about
any real ISP.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from checker import (
    DEMO_PLANS,
    DEMO_TESTS,
    PlanReport,
    list_plans,
    log_test,
    lookup_plan,
    plan_report,
    rank_plans,
)

# Tests logged in this session start from a copy of the DEMO log,
# so the built-in DEMO data is never changed by a session.
SESSION_TESTS = list(DEMO_TESTS)


def _bar(pct: float, width: int = 30) -> str:
    """A text bar showing delivered percentage (capped at 100%)."""
    filled = int(round(min(100.0, max(0.0, pct)) / 100.0 * width))
    return "#" * filled + "-" * (width - filled)


def _print_report(report: PlanReport) -> None:
    plan = report.plan
    print(f"\n{plan.code} — {plan.name} — DEMO data")
    print(f"Promised: {plan.promised_down_mbps:.0f} Mbps down / "
          f"{plan.promised_up_mbps:.0f} Mbps up — "
          f"₦{plan.price_ngn:,}/month (DEMO price)")
    print(f"Verdict: {report.verdict} — "
          f"{report.avg_down_delivered_pct:.1f}% of promised download "
          f"delivered on average")
    print("=" * 60)
    print(f"Tests in log: {len(report.tests)}")
    print(f"Average measured: {report.avg_down_mbps:.1f} Mbps down / "
          f"{report.avg_up_mbps:.1f} Mbps up")
    print(f"Average delivered: {report.avg_down_delivered_pct:.1f}% down / "
          f"{report.avg_up_delivered_pct:.1f}% up")
    print(f"Average latency: {report.avg_latency_ms:.1f} ms")
    print(f"Uptime: {report.avg_uptime_pct:.2f}% average, "
          f"{report.min_uptime_pct:.1f}% lowest single test")
    print(f"Best area: {report.best_area} "
          f"({report.best_area_pct:.1f}% delivered)")
    print(f"Worst area: {report.worst_area} "
          f"({report.worst_area_pct:.1f}% delivered)")
    print(f"Shortfalls: {report.shortfall_count} shortfall(s), "
          f"{report.severe_shortfall_count} severe shortfall(s)")
    print("\nTests:")
    for comparison in report.comparisons:
        test = comparison.test
        flag = f" [{comparison.shortfall}]" if comparison.shortfall else ""
        print(f"  {test.when} — {test.area}: "
              f"{test.measured_down_mbps:.0f}/{test.measured_up_mbps:.0f} Mbps, "
              f"{test.latency_ms:.0f} ms, uptime {test.uptime_pct:.1f}% — "
              f"{comparison.down_delivered_pct:.1f}% delivered{flag}")
    print("\nFindings:")
    for finding in report.findings:
        print(f"  - {finding}")


def _print_ranked(reports: list[PlanReport]) -> None:
    print("\nNetTruth — delivered vs promised, by plan (DEMO data)")
    print("=" * 60)
    for i, report in enumerate(reports, start=1):
        plan = report.plan
        pct = report.avg_down_delivered_pct
        print(f"{i}. {plan.code} ({plan.name}) — promised "
              f"{plan.promised_down_mbps:.0f} Mbps, avg measured "
              f"{report.avg_down_mbps:.1f} Mbps — {pct:.1f}% delivered — "
              f"{report.verdict}")
        print(f"   [{_bar(pct)}] {pct:.1f}%  "
              f"(uptime {report.avg_uptime_pct:.2f}%)")
    print("\nThis ranking comes from fictional DEMO data. It says "
          "nothing about any real ISP.")


def _report_json(report: PlanReport) -> dict:
    return {
        "plan": report.plan.code,
        "name": report.plan.name,
        "promised_down_mbps": report.plan.promised_down_mbps,
        "promised_up_mbps": report.plan.promised_up_mbps,
        "price_ngn": report.plan.price_ngn,
        "demo": True,
        "avg_down_mbps": round(report.avg_down_mbps, 2),
        "avg_up_mbps": round(report.avg_up_mbps, 2),
        "avg_down_delivered_pct": round(report.avg_down_delivered_pct, 2),
        "avg_up_delivered_pct": round(report.avg_up_delivered_pct, 2),
        "avg_latency_ms": round(report.avg_latency_ms, 2),
        "avg_uptime_pct": round(report.avg_uptime_pct, 2),
        "min_uptime_pct": report.min_uptime_pct,
        "best_area": report.best_area,
        "best_area_pct": round(report.best_area_pct, 2),
        "worst_area": report.worst_area,
        "worst_area_pct": round(report.worst_area_pct, 2),
        "shortfall_count": report.shortfall_count,
        "severe_shortfall_count": report.severe_shortfall_count,
        "verdict": report.verdict,
        "tests": [
            {
                "area": c.test.area,
                "when": c.test.when,
                "measured_down_mbps": c.test.measured_down_mbps,
                "measured_up_mbps": c.test.measured_up_mbps,
                "latency_ms": c.test.latency_ms,
                "uptime_pct": c.test.uptime_pct,
                "down_delivered_pct": round(c.down_delivered_pct, 2),
                "shortfall": c.shortfall,
            }
            for c in report.comparisons
        ],
        "findings": report.findings,
    }


def _unknown_plan(value: str) -> None:
    print(f"\nUnknown plan: '{value}'")
    print("Known DEMO plans:")
    for plan in DEMO_PLANS:
        print(f"  {plan.code} ({plan.name}) — promised "
              f"{plan.promised_down_mbps:.0f} Mbps down")
    print("Or use 'all' to see every plan ranked.")


def _handle_plan(value: str) -> int:
    if not value:
        print("\nNo plan entered.")
        _unknown_plan(value)
        return 1
    if value.strip().lower() == "all":
        _print_ranked(rank_plans(SESSION_TESTS))
        return 0
    report = plan_report(value, SESSION_TESTS)
    if report is None:
        _unknown_plan(value)
        return 1
    _print_report(report)
    return 0


def _prompt_float(prompt: str) -> float:
    while True:
        raw = input(prompt).strip()
        try:
            return float(raw)
        except ValueError:
            print("  That is not a number — try again.")


def _log_a_test() -> None:
    print("\nLog a speed test (DEMO log — this session only).")
    print("Plans:")
    for plan in DEMO_PLANS:
        print(f"  {plan.code} ({plan.name}) — promised "
              f"{plan.promised_down_mbps:.0f} Mbps down")
    code = input("\nPlan code: ").strip()
    plan = lookup_plan(code)
    if plan is None:
        _unknown_plan(code)
        return
    area = input("Area/street: ").strip()
    down = _prompt_float("Measured download (Mbps): ")
    up = _prompt_float("Measured upload (Mbps): ")
    latency = _prompt_float("Latency (ms): ")
    uptime = _prompt_float("Uptime (%): ")
    when = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        entry = log_test(SESSION_TESTS, plan.code, area, when,
                         down, up, latency, uptime)
    except ValueError as exc:
        print(f"\nCould not log the test: {exc}")
        return
    from checker import compare_test  # local import keeps the top tidy
    comparison = compare_test(entry, plan)
    print(f"\nLogged: {entry.area} — {entry.measured_down_mbps:.1f} Mbps "
          f"down / {entry.measured_up_mbps:.1f} Mbps up, "
          f"{entry.latency_ms:.0f} ms, uptime {entry.uptime_pct:.1f}%")
    print(f"That is {comparison.down_delivered_pct:.1f}% of the promised "
          f"{plan.promised_down_mbps:.0f} Mbps download"
          + (f" — {comparison.shortfall}" if comparison.shortfall else
             " — no shortfall"))
    print("(DEMO log — this entry is not a real speed test and is kept "
          "only for this session.)")


def _interactive() -> int:
    print("NetTruth — internet speed and uptime truth-checker "
          "(DEMO data).\n")
    while True:
        print("1. View a plan's truth report")
        print("2. View all plans ranked")
        print("3. Log a speed test")
        print("4. Quit")
        choice = input("\nChoose 1-4: ").strip()
        if choice == "1":
            value = input("Plan code (e.g. ISP A): ").strip()
            _handle_plan(value)
        elif choice == "2":
            _print_ranked(rank_plans(SESSION_TESTS))
        elif choice == "3":
            _log_a_test()
        elif choice == "4":
            print("\nGoodbye — remember, every figure here is DEMO data.")
            return 0
        else:
            print("\nPlease choose 1, 2, 3 or 4.")
        print()


def _example() -> None:
    """Show the full ranked list plus one single-plan detail."""
    _print_ranked(rank_plans(SESSION_TESTS))
    print("\n--- Single-plan detail (worst-delivering plan) ---")
    worst = rank_plans(SESSION_TESTS)[-1]
    _print_report(worst)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check internet speed truth: measured vs promised, "
                    "from DEMO speed-test data. This tool uses fictional "
                    "demo data only and does not measure any real "
                    "connection."
    )
    parser.add_argument("--plan",
                        help="Plan code, e.g. 'ISP A', or 'all'")
    parser.add_argument("--example", action="store_true",
                        help="Show the full ranked list of plans plus one "
                             "single-plan detail")
    parser.add_argument("--interactive", action="store_true",
                        help="Log tests and view reports interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.json and args.plan and args.plan.strip().lower() == "all":
        print(json.dumps(
            [_report_json(r) for r in rank_plans(SESSION_TESTS)],
            indent=2))
        return 0

    if args.example:
        if args.json:
            print(json.dumps(
                [_report_json(r) for r in rank_plans(SESSION_TESTS)],
                indent=2))
            return 0
        _example()
        return 0

    if args.plan:
        if args.json:
            report = plan_report(args.plan, SESSION_TESTS)
            if report is None:
                _unknown_plan(args.plan)
                return 1
            print(json.dumps(_report_json(report), indent=2))
            return 0
        return _handle_plan(args.plan)

    if args.json:
        # --json with no plan: JSON for the ranked list.
        print(json.dumps(
            [_report_json(r) for r in rank_plans(SESSION_TESTS)],
            indent=2))
        return 0

    if args.interactive or len(sys.argv) == 1:
        return _interactive()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
