# Replication freeze (iteration 06, protocol P12)

*Frozen 2026-12-11, under the mandate delegated by the project owner.*

From the commit that adds this file, the following are fixed and are not changed
because of replication results:

| What | Where |
|---|---|
| Study panel v2 (unchanged) | `configs/harnesses/H000`–`H111` |
| Fingerprints (unchanged since 2026-12-05) | `results/fingerprints/20261205T173550Z` (bank v1), `results/fingerprints_v2/20261211T021916Z` (bank v2) |
| Twelve replication templates, seeds 9001–9004 | `src/harness_lab/heldout2.py`, `replication_templates.md` |
| Calibration data for the refitted baselines | `results/test_*` (the final test) and `results/04_check_reminder_*` |
| Questions, outcome table and analysis | `iterations/06_replication.md`, `analyze_replication.py` |

Run once with `studies/01_geometry/run_replication.sh`. All twelve templates are
reported; nothing is excluded because of its results. A crashed run is re-run for
the missing episodes with the same command, and logged.
