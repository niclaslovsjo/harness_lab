# Panel v3 freeze (iteration 08, protocol P14)

*Frozen 2026-12-13, under the project owner's approval of iteration 08 (2026-12-12).*

From the commit that adds this file, the following are fixed and are not changed
because of main-run results:

| What | Where |
|---|---|
| Panel v3: `V00010, V00100, V00111, V01001, V01011, V10011, V11000, V11010` | `configs/harnesses_v3/`, `panel_v3.json` |
| Fingerprints (bank v1, all 32 candidates) | `results/fingerprints_v3_candidates/20261213T100847Z` |
| Spider 1.0, eligibility, grading, task selection (unchanged from iteration 07) | `fetch_spider.sh`, `src/harness_lab/spider.py`, `spider_tasks.json` (main) |
| k = 8: the first 8 questions of each of the 40 main databases = 320 tasks, from the pilot's speed alone (23.1 s per episode → 18.9 h) | [iteration 08](iterations/08_decisive_panel.md), "Checks before the main run" |
| Gate, questions, outcome table and analysis, including the zero-weight B2 convention | `iterations/08_decisive_panel.md`, `analyze_panel_v3.py`, [protocol P14](protocol.md) |

Run once with `studies/01_geometry/run_panel_v3_main.sh` (2,560 episodes). All 320
tasks are reported; nothing is excluded because of its results. A stopped run is
continued with `run_spider.py --resume <dir>` at the same commit, and logged.
