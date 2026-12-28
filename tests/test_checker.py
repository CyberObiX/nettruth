"""Tests for NetTruth."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_PLANS,
    DEMO_TESTS,
    SpeedTest,
    compare_test,
    delivered_pct,
    list_plans,
    log_test,
    lookup_plan,
    plan_report,
    rank_plans,
    shortfall_flag,
    tests_for_plan,
)

HERE = Path(__file__).parent.parent


class TestDeliveredPct(unittest.TestCase):
    def test_full_delivery_is_100(self):
        self.assertEqual(delivered_pct(50, 50), 100.0)

    def test_half_delivery_is_50(self):
        self.assertEqual(delivered_pct(25, 50), 50.0)

    def test_over_delivery_above_100(self):
        self.assertEqual(delivered_pct(52, 50), 104.0)

    def test_zero_measured_is_zero(self):
        self.assertEqual(delivered_pct(0, 50), 0.0)

    def test_zero_promised_is_zero(self):
        self.assertEqual(delivered_pct(50, 0), 0.0)

    def test_negative_measured_treated_as_zero(self):
        self.assertEqual(delivered_pct(-5, 50), 0.0)


class TestShortfallFlag(unittest.TestCase):
    def test_at_or_above_70_no_flag(self):
        self.assertIsNone(shortfall_flag(35, 50))
        self.assertIsNone(shortfall_flag(50, 50))

    def test_below_70_is_shortfall(self):
        self.assertEqual(shortfall_flag(34, 50), "SHORTFALL")

    def test_below_50_is_severe_shortfall(self):
        self.assertEqual(shortfall_flag(24, 50), "SEVERE SHORTFALL")

    def test_exactly_50_is_shortfall_not_severe(self):
        self.assertEqual(shortfall_flag(25, 50), "SHORTFALL")


class TestCompareTest(unittest.TestCase):
    def test_compare_good_test(self):
        test = SpeedTest("ISP A", "Town Centre", "2026-12-20 09:14 WAT",
                         48.0, 24.0, 12.0, 99.9)
        comparison = compare_test(test)
        self.assertEqual(comparison.down_delivered_pct, 96.0)
        self.assertEqual(comparison.up_delivered_pct, 96.0)
        self.assertIsNone(comparison.shortfall)

    def test_compare_bad_test_flags_severe(self):
        test = SpeedTest("ISP C", "Town Centre", "2026-12-20 09:33 WAT",
                         9.0, 4.0, 45.0, 95.0)
        comparison = compare_test(test)
        self.assertEqual(comparison.down_delivered_pct, 36.0)
        self.assertEqual(comparison.up_delivered_pct, 40.0)
        self.assertEqual(comparison.shortfall, "SEVERE SHORTFALL")

    def test_compare_unknown_plan_raises(self):
        test = SpeedTest("ISP Z", "Nowhere", "2026-12-20 09:00 WAT",
                         10.0, 5.0, 20.0, 99.0)
        with self.assertRaises(ValueError):
            compare_test(test)


class TestLookup(unittest.TestCase):
    def test_lookup_by_code(self):
        plan = lookup_plan("ISP A")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.name, "Home 50")

    def test_lookup_by_plan_name(self):
        plan = lookup_plan("Home 100")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.code, "ISP B")

    def test_lookup_case_insensitive(self):
        plan = lookup_plan("isp c")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.name, "Basic 25")

    def test_lookup_unknown_returns_none(self):
        self.assertIsNone(lookup_plan("ISP Z"))

    def test_lookup_empty_input_returns_none(self):
        self.assertIsNone(lookup_plan(""))
        self.assertIsNone(lookup_plan("   "))
        self.assertIsNone(lookup_plan(None))

    def test_demo_plans_count(self):
        self.assertEqual(len(DEMO_PLANS), 4)
        self.assertEqual(list_plans(), ["ISP A", "ISP B", "ISP C", "ISP D"])

    def test_demo_tests_count(self):
        self.assertEqual(len(DEMO_TESTS), 15)
        self.assertEqual(len(tests_for_plan("ISP A")), 4)
        self.assertEqual(len(tests_for_plan("ISP B")), 4)
        self.assertEqual(len(tests_for_plan("ISP C")), 4)
        self.assertEqual(len(tests_for_plan("ISP D")), 3)


class TestLogTest(unittest.TestCase):
    def test_log_appends_and_returns_entry(self):
        tests = list(DEMO_TESTS)
        entry = log_test(tests, "ISP A", "Test Street", "2026-12-22 10:00",
                         40.0, 20.0, 15.0, 99.0)
        self.assertEqual(len(tests), 16)
        self.assertEqual(entry.plan_code, "ISP A")
        self.assertEqual(entry.area, "Test Street")
        self.assertEqual(entry.measured_down_mbps, 40.0)

    def test_log_unknown_plan_raises(self):
        with self.assertRaises(ValueError):
            log_test(list(DEMO_TESTS), "ISP Z", "Test Street",
                     "2026-12-22 10:00", 40.0, 20.0, 15.0, 99.0)

    def test_log_blank_area_raises(self):
        with self.assertRaises(ValueError):
            log_test(list(DEMO_TESTS), "ISP A", "   ",
                     "2026-12-22 10:00", 40.0, 20.0, 15.0, 99.0)

    def test_log_negative_measurement_raises(self):
        with self.assertRaises(ValueError):
            log_test(list(DEMO_TESTS), "ISP A", "Test Street",
                     "2026-12-22 10:00", -1.0, 20.0, 15.0, 99.0)

    def test_log_uptime_clamped_to_100(self):
        entry = log_test(list(DEMO_TESTS), "ISP A", "Test Street",
                         "2026-12-22 10:00", 40.0, 20.0, 15.0, 120.0)
        self.assertEqual(entry.uptime_pct, 100.0)

    def test_logged_test_changes_report(self):
        tests = list(DEMO_TESTS)
        report_before = plan_report("ISP C", tests)
        log_test(tests, "ISP C", "Test Street", "2026-12-22 10:00",
                 25.0, 10.0, 10.0, 100.0)
        report_after = plan_report("ISP C", tests)
        self.assertIsNotNone(report_before)
        self.assertIsNotNone(report_after)
        self.assertGreater(report_after.avg_down_delivered_pct,
                           report_before.avg_down_delivered_pct)


class TestPlanReport(unittest.TestCase):
    def test_isp_a_delivers(self):
        report = plan_report("ISP A")
        self.assertIsNotNone(report)
        self.assertEqual(report.verdict, "DELIVERS")
        self.assertAlmostEqual(report.avg_down_mbps, 47.5)
        self.assertAlmostEqual(report.avg_up_mbps, 23.75)
        self.assertAlmostEqual(report.avg_down_delivered_pct, 95.0)
        self.assertAlmostEqual(report.avg_up_delivered_pct, 95.0)
        self.assertAlmostEqual(report.avg_latency_ms, 15.5)
        self.assertAlmostEqual(report.avg_uptime_pct, 99.55)
        self.assertAlmostEqual(report.min_uptime_pct, 98.8)
        self.assertEqual(report.best_area, "University Road")
        self.assertAlmostEqual(report.best_area_pct, 104.0)
        self.assertEqual(report.worst_area, "GRA")
        self.assertAlmostEqual(report.worst_area_pct, 88.0)
        self.assertEqual(report.shortfall_count, 0)
        self.assertEqual(report.severe_shortfall_count, 0)

    def test_isp_b_underdelivers(self):
        report = plan_report("ISP B")
        self.assertIsNotNone(report)
        self.assertEqual(report.verdict, "UNDERDELIVERS")
        self.assertAlmostEqual(report.avg_down_mbps, 74.0)
        self.assertAlmostEqual(report.avg_down_delivered_pct, 74.0)
        self.assertAlmostEqual(report.avg_up_delivered_pct, 74.0)
        self.assertAlmostEqual(report.avg_uptime_pct, 98.625)
        self.assertEqual(report.best_area, "GRA")
        self.assertAlmostEqual(report.best_area_pct, 81.0)
        self.assertEqual(report.worst_area, "Market Road")
        self.assertAlmostEqual(report.worst_area_pct, 65.0)
        self.assertEqual(report.shortfall_count, 1)
        self.assertEqual(report.severe_shortfall_count, 0)

    def test_isp_c_misleading(self):
        report = plan_report("ISP C")
        self.assertIsNotNone(report)
        self.assertEqual(report.verdict, "MISLEADING")
        self.assertAlmostEqual(report.avg_down_mbps, 10.75)
        self.assertAlmostEqual(report.avg_up_mbps, 4.5)
        self.assertAlmostEqual(report.avg_down_delivered_pct, 43.0)
        self.assertAlmostEqual(report.avg_up_delivered_pct, 45.0)
        self.assertAlmostEqual(report.avg_latency_ms, 43.25)
        self.assertAlmostEqual(report.avg_uptime_pct, 95.175)
        self.assertAlmostEqual(report.min_uptime_pct, 92.0)
        self.assertEqual(report.best_area, "University Road")
        self.assertAlmostEqual(report.best_area_pct, 56.0)
        self.assertEqual(report.worst_area, "Market Road")
        self.assertAlmostEqual(report.worst_area_pct, 32.0)
        self.assertEqual(report.shortfall_count, 1)
        self.assertEqual(report.severe_shortfall_count, 3)

    def test_isp_d_delivers(self):
        report = plan_report("ISP D")
        self.assertIsNotNone(report)
        self.assertEqual(report.verdict, "DELIVERS")
        self.assertAlmostEqual(report.avg_down_mbps, 185.0)
        self.assertAlmostEqual(report.avg_down_delivered_pct, 92.5)
        self.assertAlmostEqual(report.avg_up_delivered_pct, 91.0)
        self.assertAlmostEqual(report.avg_uptime_pct, 99.7)
        self.assertEqual(report.best_area, "Town Centre")
        self.assertAlmostEqual(report.best_area_pct, 96.0)
        self.assertEqual(report.worst_area, "New Layout")
        self.assertAlmostEqual(report.worst_area_pct, 89.0)
        self.assertEqual(report.shortfall_count, 0)
        self.assertEqual(report.severe_shortfall_count, 0)

    def test_unknown_plan_returns_none(self):
        self.assertIsNone(plan_report("ISP Z"))

    def test_plan_with_no_tests_returns_none(self):
        self.assertIsNone(plan_report("ISP A", tests=[]))

    def test_every_finding_mentions_demo(self):
        for plan in DEMO_PLANS:
            report = plan_report(plan.code)
            self.assertIsNotNone(report)
            self.assertTrue(report.findings)
            for finding in report.findings:
                self.assertIn("DEMO", finding)

    def test_verdict_matches_thresholds(self):
        # 95.0% -> DELIVERS, 74.0% -> UNDERDELIVERS, 43.0% -> MISLEADING
        self.assertEqual(plan_report("ISP A").verdict, "DELIVERS")
        self.assertEqual(plan_report("ISP B").verdict, "UNDERDELIVERS")
        self.assertEqual(plan_report("ISP C").verdict, "MISLEADING")
        self.assertEqual(plan_report("ISP D").verdict, "DELIVERS")


class TestRanking(unittest.TestCase):
    def test_ranking_covers_all_plans(self):
        ranked = rank_plans()
        self.assertEqual(len(ranked), 4)

    def test_ranking_is_best_delivery_first(self):
        ranked = rank_plans()
        pcts = [r.avg_down_delivered_pct for r in ranked]
        self.assertEqual(pcts, sorted(pcts, reverse=True))

    def test_ranking_order(self):
        ranked = rank_plans()
        codes = [r.plan.code for r in ranked]
        self.assertEqual(codes, ["ISP A", "ISP D", "ISP B", "ISP C"])


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("ISP A", result.stdout)
        self.assertIn("95.0% delivered", result.stdout)
        self.assertIn("DELIVERS", result.stdout)
        self.assertIn("MISLEADING", result.stdout)
        self.assertIn("DEMO", result.stdout)

    def test_cli_single_plan_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--plan", "ISP C"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("43.0%", result.stdout)
        self.assertIn("MISLEADING", result.stdout)
        self.assertIn("SEVERE SHORTFALL", result.stdout)

    def test_cli_all_plans_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--plan", "all"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("ISP D", result.stdout)

    def test_cli_unknown_plan_exits_nonzero(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--plan", "ISP Z"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown plan", result.stdout)

    def test_cli_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--plan", "ISP C", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["plan"], "ISP C")
        self.assertEqual(data["verdict"], "MISLEADING")
        self.assertAlmostEqual(data["avg_down_delivered_pct"], 43.0)
        self.assertTrue(data["demo"])

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 4)
        self.assertEqual(data[0]["plan"], "ISP A")
        self.assertEqual(data[-1]["plan"], "ISP C")


if __name__ == "__main__":
    unittest.main()
