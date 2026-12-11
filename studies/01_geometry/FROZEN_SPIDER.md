# Spider freeze (iteration 07, protocol P13)

*Frozen 2026-12-11, with the project owner's approval of iteration 07.*

From the commit that adds this file, the following are fixed and are not changed
because of main-run results:

| What | Where |
|---|---|
| Study panel v2 (unchanged) | `configs/harnesses/H000`–`H111` |
| Fingerprints (unchanged) | `results/fingerprints/20261205T173550Z` (bank v1), `results/fingerprints_v2/20261211T021916Z` (bank v2) |
| Spider 1.0, pinned by SHA-256 | `fetch_spider.sh`, `src/harness_lab/spider.py` |
| Eligibility rules, grading, task selection: 40 test databases × k = 10 questions = 400 tasks | `src/harness_lab/spider.py`, `spider_tasks.json` (main) |
| k = 10, from the pilot's speed alone (18.1 s per episode → 18.5 h) | [iteration 07](iterations/07_spider.md), pilot section |
| Calibration data for the refitted baselines | `results/test_*`, `results/test2_*` (24 held-out templates) |
| Gate, questions, outcome table and analysis | `iterations/07_spider.md`, `analyze_spider.py` |

Run once with `studies/01_geometry/run_spider_main.sh` (3,200 episodes). All 400
tasks are reported; nothing is excluded because of its results. A stopped run is
continued with `run_spider.py --resume <dir>` at the same commit, and logged.
