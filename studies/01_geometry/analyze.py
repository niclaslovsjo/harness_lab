"""Study 01 analysis: behavioral distances vs. held-out outcome distances.

    uv run python studies/01_geometry/analyze.py \
        --fingerprints results/fingerprints/<ts> \
        --calibration 'results/04_check_reminder_*/*' \
        --test 'results/test_*/*' --name analysis

All paths are relative to studies/01_geometry/. Implements README sections 6-7
and the frozen analysis plan in protocol.md. Representations: M1 (tool), M2
(argument), M3 (combined); baselines B1 (Hamming), B2 (learned weights), B2+
(Gram matrix of effect profiles), B3 (TF-IDF text), B4 (calibration outcomes).
Primary: Spearman(M3, split-half d_Y^2) - Spearman(B2, same), family bootstrap.

A dry run (--dry-run) uses development episodes in place of test episodes, to
check the pipeline end to end without touching the held-out templates.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from harness_lab import geometry as g
from harness_lab.harness import load_harnesses
from harness_lab.provenance import code_version

HERE = Path(__file__).parent
B2_LAMBDA = 1.0          # frozen: shrinkage of B2 weights towards their mean
N_BOOT = 2000            # frozen: family bootstrap replicates
BOOT_SEED = 0


def load_fingerprints(d: Path, names: list[str]):
    tool, arg = {n: {} for n in names}, {n: {} for n in names}
    for line in open(d / "measurements.jsonl"):
        r = json.loads(line)
        n = r["harness"]
        if n not in tool:          # e.g. candidates that were not selected for the panel
            continue
        tool[n][r["probe_id"]] = r["tool"]["probs"]
        if "args" in r:
            arg[n][r["probe_id"]] = r["args"]["probs"]
    probes = sorted(tool[names[0]])
    aprobes = sorted(arg[names[0]])
    T = [np.array([tool[n][p] for p in probes]) for n in names]
    A = [np.array([arg[n][p] for p in aprobes]) for n in names]
    return T, A, probes, aprobes


def load_outcomes(dirs: list[Path], names: list[str], rename=None):
    """-> (N, T, S) success array, template list, seed list per template."""
    rows = {}
    for d in dirs:
        for line in open(d / "episodes.jsonl"):
            e = json.loads(line)
            h = rename(e["harness"]) if rename else e["harness"]
            tmpl, seed = e["task_id"].rsplit("-", 1)
            rows.setdefault(tmpl, {}).setdefault(int(seed), {}).setdefault(h, []).append(float(e["success"]))
    templates = sorted(rows)
    seeds = [sorted(rows[t]) for t in templates]
    s = len(seeds[0])
    if any(len(x) != s for x in seeds):
        raise ValueError("every template needs the same number of instances")
    out = np.zeros((len(names), len(templates), s))
    for ti, t in enumerate(templates):
        for si, sd in enumerate(seeds[ti]):
            for hi, h in enumerate(names):
                vals = rows[t][sd].get(h)
                if not vals:
                    raise ValueError(f"missing episodes: {h} {t} {sd}")
                out[hi, ti, si] = np.mean(vals)
    return out, templates, seeds


def canonical_text(h) -> str:
    return json.dumps(h.spec, sort_keys=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", required=True)
    ap.add_argument("--calibration", required=True, help="glob of calibration run folders")
    ap.add_argument("--test", required=True, help="glob of test run folders")
    ap.add_argument("--name", default="analysis")
    ap.add_argument("--dry-run", action="store_true",
                    help="test folders hold development episodes (pipeline check only)")
    args = ap.parse_args()

    panel = load_harnesses(HERE / "configs" / "harnesses")
    names = [h.name for h in panel]
    factors = np.array([[h.factors["memory"], h.factors["instructions"], h.factors["feedback"]]
                        for h in panel])
    pairs = g.pairs(len(names))

    T, A, probes, aprobes = load_fingerprints(HERE / args.fingerprints, names)
    m1 = g.hellinger_pairs([g.fingerprint(t) for t in T])
    m2 = g.hellinger_pairs([g.fingerprint(a) for a in A])
    m3 = g.combined(m1, m2)

    cal_dirs = sorted(HERE.glob(args.calibration))
    test_dirs = sorted(HERE.glob(args.test))
    if not cal_dirs or not test_dirs:
        sys.exit("no calibration or test folders matched")
    if not args.dry_run:
        for d in test_dirs:
            if json.loads((d / "config.json").read_text()).get("split") != "test":
                sys.exit(f"{d} is not a test-split run (use --dry-run for development data)")
    to_panel = lambda n: "H" + n[1:] if n.startswith("C") else n  # noqa: E731 (iteration 04 names)
    cal, cal_t, _ = load_outcomes(cal_dirs, names, rename=to_panel)
    test, test_t, test_seeds = load_outcomes(test_dirs, names, rename=to_panel if args.dry_run else None)

    w, b2 = g.b2_learned(factors, g.dy2_split_half(cal), B2_LAMBDA)
    reps = {
        "M1_tool": m1, "M2_argument": m2, "M3_combined": m3,
        "B1_hamming": g.b1_hamming(factors), "B2_learned": b2,
        "B2plus_gram": g.b2plus_gram(factors, g.q_hat(cal)),
        "B3_textual": g.b3_textual([canonical_text(h) for h in panel]),
        "B4_fewshot": g.dy_plugin(cal),
    }
    y = g.dy2_split_half(test)
    corr = {k: g.spearman(v, y) for k, v in reps.items()}
    primary = g.primary_contrast(m3, b2, test, n_boot=N_BOOT, seed=BOOT_SEED)
    m3_vs_b4 = g.primary_contrast(m3, reps["B4_fewshot"], test, n_boot=N_BOOT, seed=BOOT_SEED)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / (args.name + ("_DRYRUN" if args.dry_run else "")) / stamp
    out.mkdir(parents=True)
    result = {
        "dry_run": args.dry_run, "code": code_version(), "argv": sys.argv,
        "harnesses": names, "pairs": [[names[i], names[j]] for i, j in pairs],
        "probes": probes, "argument_probes": aprobes,
        "calibration_templates": cal_t, "test_templates": test_t, "test_seeds": test_seeds,
        "b2_weights": w.tolist(), "b2_lambda": B2_LAMBDA,
        "distances": {k: v.tolist() for k, v in reps.items()},
        "test_dy_plugin": g.dy_plugin(test).tolist(), "test_dy2_split_half": y.tolist(),
        "spearman_with_test_dy2": corr,
        "primary_M3_minus_B2": primary, "secondary_M3_minus_B4": m3_vs_b4,
    }
    (out / "analysis.json").write_text(json.dumps(result, indent=1))
    lines = [("DRY RUN on development data: not a test of the hypothesis.\n" if args.dry_run else ""),
             f"Test families: {len(test_t)}, instances per family: {test.shape[2]}",
             f"B2 weights (M, I, F): {np.round(w, 3).tolist()}",
             "Spearman with split-half test d_Y^2:"]
    lines += [f"  {k:14} {v:+.3f}" for k, v in corr.items()]
    lines += [f"PRIMARY  M3 - B2 = {primary['diff']:+.3f}  95% CI [{primary['ci95'][0]:+.3f}, {primary['ci95'][1]:+.3f}]"
              f"  (bootstrap defined {primary['n_boot_defined']}/{N_BOOT})",
              f"SECOND.  M3 - B4 = {m3_vs_b4['diff']:+.3f}  95% CI [{m3_vs_b4['ci95'][0]:+.3f}, {m3_vs_b4['ci95'][1]:+.3f}]"]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
