# Study 01 protocol freeze

*Frozen 2026-12-11, with the project owner's approval.*

From the commit that adds this file, the following are fixed and are not changed
because of test results. Any later deviation is logged in `protocol.md` as a new,
dated entry and reported as a deviation.

| What | Where |
|---|---|
| Study panel v2 (eight harnesses) | `configs/harnesses/H000`–`H111` |
| Probe bank (24 probes), kept unchanged despite saturation (P10) | `src/harness_lab/probe_bank.py` (P8) |
| Fingerprints of the panel | `results/fingerprints/20261205T173550Z` |
| Held-out templates and test seeds 9001–9004 | `src/harness_lab/heldout.py`, `heldout_templates.md` (P6) |
| Analysis plan and reading table | `protocol.md` (P9) |
| Analysis code | `analyze.py`, `src/harness_lab/geometry.py` |
| Calibration data | `results/04_check_reminder_*` |

**The final test is run once:**

    studies/01_geometry/run_test.sh

and analysed with:

    uv run python studies/01_geometry/analyze.py \
        --fingerprints results/fingerprints/20261205T173550Z \
        --calibration 'results/04_check_reminder_*/*' \
        --test 'results/test_*/*' --name analysis

All twelve templates are reported. No template, seed or harness is excluded
because of its results. If a run crashes, the missing episodes are re-run with
the same command for that template, and the crash is logged.
