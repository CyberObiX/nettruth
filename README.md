# NetTruth

A small tool that checks whether an internet plan delivers the
speed it promises — measured speed against promised speed, plan by
plan and street by street — so a buyer can see what a plan
actually delivers before paying for it.

## The problem

ISPs advertise 100 Mbps and deliver 5. The headline number on a
plan is a promise, not a measurement, and the gap between the two
is what a remote worker, a student or a small business actually
lives with: video calls that freeze, uploads that crawl, a
connection that drops in the evening. The gap is also not the
same everywhere — one street may get nearly the full speed while
the next street over gets a third of it.

The truth is visible in the speed-test log: run tests at
different times of day, in different areas, and compare each
measurement against the promise. This tool does exactly that
comparison — percentage delivered, shortfall flags, best and
worst area, uptime — and turns it into a plain verdict per plan.

## What it checks

| Check | Why it matters |
| --- | --- |
| Measured vs promised download/upload | The core question: what percentage of the advertised speed actually arrives |
| Shortfall flag | A test below 70% of the promise is flagged a SHORTFALL; below 50% a SEVERE SHORTFALL |
| Average delivered per plan | One bad test is noise; the average across the log is the pattern |
| Best and worst area | Delivery varies by street — the gap between the best and worst area shows where a plan fails |
| Uptime summary | Speed means little if the connection keeps dropping; average and lowest uptime are shown |
| Verdict | **DELIVERS** (90%+ of promised download on average), **UNDERDELIVERS** (70–89%), **MISLEADING** (below 70%) |

A verdict of MISLEADING means "do not buy this plan on its
headline speed". A verdict of DELIVERS means the plan gives you
roughly what it promises. Neither verdict is a guarantee about
tomorrow — speeds vary with time of day, congestion and the
connection itself.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/nettruth.git
cd nettruth
```

## Run

**Command line — the built-in example (full ranked list plus one
single-plan detail):**

```bash
python cli.py --example
```

**Command line — one plan, by code or plan name:**

```bash
python cli.py --plan "ISP A"
python cli.py --plan "Home 100"
```

**Command line — all plans, ranked best delivery first:**

```bash
python cli.py --plan all
```

**Command line — interactive (log a test, view a plan report):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --plan "ISP C" --json
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8021
```

The web UI shows every plan with a delivered-vs-promised bar, a
per-plan detail page, and a log-a-test form. Tests logged through
the CLI or the web form are kept in memory for that session only;
the built-in DEMO log is never changed.

## Example

```bash
$ python cli.py --example

NetTruth — delivered vs promised, by plan (DEMO data)
============================================================
1. ISP A (Home 50) — promised 50 Mbps, avg measured 47.5 Mbps — 95.0% delivered — DELIVERS
   [############################--] 95.0%  (uptime 99.55%)
2. ISP D (Pro 200) — promised 200 Mbps, avg measured 185.0 Mbps — 92.5% delivered — DELIVERS
   [############################--] 92.5%  (uptime 99.70%)
3. ISP B (Home 100) — promised 100 Mbps, avg measured 74.0 Mbps — 74.0% delivered — UNDERDELIVERS
   [######################--------] 74.0%  (uptime 98.62%)
4. ISP C (Basic 25) — promised 25 Mbps, avg measured 10.8 Mbps — 43.0% delivered — MISLEADING
   [#############-----------------] 43.0%  (uptime 95.17%)

This ranking comes from fictional DEMO data. It says nothing about any real ISP.

--- Single-plan detail (worst-delivering plan) ---

ISP C — Basic 25 — DEMO data
Promised: 25 Mbps down / 10 Mbps up — ₦8,000/month (DEMO price)
Verdict: MISLEADING — 43.0% of promised download delivered on average
============================================================
Tests in log: 4
Average measured: 10.8 Mbps down / 4.5 Mbps up
Average delivered: 43.0% down / 45.0% up
Average latency: 43.2 ms
Uptime: 95.17% average, 92.0% lowest single test
Best area: University Road (56.0% delivered)
Worst area: Market Road (32.0% delivered)
Shortfalls: 1 shortfall(s), 3 severe shortfall(s)

Tests:
  2026-12-20 09:33 WAT — Town Centre: 9/4 Mbps, 45 ms, uptime 95.0% — 36.0% delivered [SEVERE SHORTFALL]
  2026-12-20 20:02 WAT — New Layout: 12/5 Mbps, 38 ms, uptime 96.5% — 48.0% delivered [SEVERE SHORTFALL]
  2026-12-21 08:19 WAT — Market Road: 8/3 Mbps, 60 ms, uptime 92.0% — 32.0% delivered [SEVERE SHORTFALL]
  2026-12-21 20:47 WAT — University Road: 14/6 Mbps, 30 ms, uptime 97.2% — 56.0% delivered [SHORTFALL]

Findings:
  - Across 4 DEMO test(s), ISP C (Basic 25) delivered an average of 10.8 Mbps down / 4.5 Mbps up against a promise of 25 / 10 Mbps — that is 43.0% of the promised download and 45.0% of the promised upload (DEMO data).
  - Best area: University Road at 56.0% of promised download; worst area: Market Road at 32.0% — a gap of 24.0 points between streets (DEMO data).
  - Average latency 43.2 ms; average uptime 95.17%, lowest single test 92.0% (DEMO data).
  - 3 of 4 test(s) delivered under half the promised download — a SEVERE SHORTFALL. At that level the plan cannot do what it is sold to do (DEMO data).
  - Verdict MISLEADING: on average this plan gives you only 43.0% of what it promises. The advertised speed does not match what the DEMO tests measured — do not buy this plan on its headline speed (DEMO data).
  - This verdict comes from fictional DEMO data — it says nothing about any real ISP. A real verdict needs real speed tests, run at different times of day, on the connection itself.
```

A plan that delivers looks very different:

```bash
$ python cli.py --plan "ISP A"

ISP A — Home 50 — DEMO data
Promised: 50 Mbps down / 25 Mbps up — ₦15,000/month (DEMO price)
Verdict: DELIVERS — 95.0% of promised download delivered on average
============================================================
Tests in log: 4
Average measured: 47.5 Mbps down / 23.8 Mbps up
Average delivered: 95.0% down / 95.0% up
Average latency: 15.5 ms
Uptime: 99.55% average, 98.8% lowest single test
Best area: University Road (104.0% delivered)
Worst area: GRA (88.0% delivered)
Shortfalls: 0 shortfall(s), 0 severe shortfall(s)
```

All plan labels, prices, areas and speed-test figures in the
examples are fictional DEMO data. No real ISP, company or
organisation is named.

## Project structure

```
nettruth/
├── checker.py             # truth engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8021)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **Demo data only.** Every plan, price, area, street, speed,
  latency and uptime figure in this project was invented for
  demonstration. The four plans (ISP A, ISP B, ISP C, ISP D) do
  not exist, and no real ISP, company or organisation is named
  anywhere.
- **It does not measure your real connection.** This tool runs no
  speed test. It only compares numbers already in its log — the
  built-in DEMO log, or tests you type in yourself. To check a
  real connection you need to run real speed tests on that
  connection, at different times of day.
- **There is no live data source.** No public feed publishes
  real-time ISP speeds or coverage by street, so this tool cannot
  look up what any real ISP delivers in any real area.
- **It cannot prove what a real ISP delivers.** A verdict of
  MISLEADING here is a verdict about fictional DEMO numbers. A
  real verdict needs a real log: many tests, many areas, many
  times of day, on the connection itself — and even then it
  describes that connection, not the ISP everywhere.
- **It cannot tell you which ISP to buy.** Speed is one factor;
  price, coverage at your address, reliability, support and
  contract terms matter too, and none of those are in this tool.

## Notes and limits

- The verdict bands are fixed: DELIVERS at 90%+ of promised
  download delivered on average, UNDERDELIVERS at 70–89%,
  MISLEADING below 70%. A single test is flagged a SHORTFALL
  below 70% and a SEVERE SHORTFALL below 50%. They are a
  demonstration of how such a check could be built, not a
  calibrated model.
- The DEMO log is small on purpose: 15 tests across 4 plans and
  5 fictional areas. A real truth-check needs a far larger log
  before any verdict means anything.
- Tests logged through the CLI or the web UI live only for that
  session. Restart the program and the log is back to the
  built-in DEMO entries.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
```

