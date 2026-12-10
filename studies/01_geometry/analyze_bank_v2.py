"""Exploratory addendum (protocol P11): bank v2 fingerprints vs. held-out outcomes.

    uv run python studies/01_geometry/analyze_bank_v2.py \
        --fingerprints-v2 results/fingerprints_v2/<ts> \
        --fingerprints-v1 results/fingerprints/20261205T173550Z \
        --calibration 'results/04_check_reminder_*/*' --test 'results/test_*/*'

Specified before any test outcome was read. Not the pre-registered primary
analysis (that is analyze.py, protocol P9); reported separately as exploratory.
Argument probes of bank v2 have 2-4 candidates, so fingerprints are built by
concatenating sqrt-probabilities per probe (the same Hellinger geometry as P9).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze as a  # noqa: E402  (frozen P9 code: loaders and constants)
from harness_lab import geometry as g  # noqa: E402
from harness_lab.harness import load_harnesses  # noqa: E402
from harness_lab.provenance import code_version  # noqa: E402

HERE = Path(__file__).parent


def ragged_fingerprints(d: Path, names: list[str]):
    """-> (tool vectors, argument vectors) per harness; each probe's distribution
    contributes sqrt(p) / sqrt(J), so ||z_i - z_j|| / sqrt(2) is the Hellinger
    distance averaged over probes, exactly as in P9."""
    tool, arg = {n: {} for n in names}, {n: {} for n in names}
    for line in open(d / "measurements.jsonl"):
        r = json.loads(line)
        tool[r["harness"]][r["probe_id"]] = r["tool"]["probs"]
        if "args" in r:
            arg[r["harness"]][r["probe_id"]] = r["args"]["probs"]
    tp, ap = sorted(tool[names[0]]), sorted(arg[names[0]])

    def vec(dists, ps):
        for p in ps:
            if abs(sum(dists[p]) - 1) > 1e-6:
                raise ValueError(f"{p}: distribution does not sum to one")
        return np.concatenate([np.sqrt(dists[p]) for p in ps]) / np.sqrt(len(ps))

    return [vec(tool[n], tp) for n in names], [vec(arg[n], ap) for n in names], tp, ap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints-v2", required=True)
    ap.add_argument("--fingerprints-v1", required=True)
    ap.add_argument("--calibration", required=True)
    ap.add_argument("--test", required=True)
    ap.add_argument("--name", default="analysis_bank_v2")
    args = ap.parse_args()

    panel = load_harnesses(HERE / "configs" / "harnesses")
    names = [h.name for h in panel]
    factors = np.array([[h.factors["memory"], h.factors["instructions"], h.factors["feedback"]]
                        for h in panel])

    Tv2, Av2, tp, apr = ragged_fingerprints(HERE / args.fingerprints_v2, names)
    m1v2, m2v2 = g.hellinger_pairs(Tv2), g.hellinger_pairs(Av2)
    m3v2 = g.combined(m1v2, m2v2)
    T1, A1, _, _ = a.load_fingerprints(HERE / args.fingerprints_v1, names)
    m3v1 = g.combined(g.hellinger_pairs([g.fingerprint(t) for t in T1]),
                      g.hellinger_pairs([g.fingerprint(x) for x in A1]))

    test_dirs = sorted(HERE.glob(args.test))
    for d in test_dirs:
        if json.loads((d / "config.json").read_text()).get("split") != "test":
            sys.exit(f"{d} is not a test-split run")
    to_panel = lambda n: "H" + n[1:] if n.startswith("C") else n  # noqa: E731
    cal, _, _ = a.load_outcomes(sorted(HERE.glob(args.calibration)), names, rename=to_panel)
    test, test_t, _ = a.load_outcomes(test_dirs, names)
    _, b2 = g.b2_learned(factors, g.dy2_split_half(cal), a.B2_LAMBDA)
    b4 = g.dy_plugin(cal)

    y = g.dy2_split_half(test)
    reps = {"M1v2_tool": m1v2, "M2v2_argument": m2v2, "M3v2_combined": m3v2, "M3v1_combined": m3v1,
            "B2_learned": b2, "B4_fewshot": b4}
    corr = {k: g.spearman(v, y) for k, v in reps.items()}
    contrasts = {
        "M3v2_minus_B2": g.primary_contrast(m3v2, b2, test, n_boot=a.N_BOOT, seed=a.BOOT_SEED),
        "M3v2_minus_B4": g.primary_contrast(m3v2, b4, test, n_boot=a.N_BOOT, seed=a.BOOT_SEED),
        "M3v2_minus_M3v1": g.primary_contrast(m3v2, m3v1, test, n_boot=a.N_BOOT, seed=a.BOOT_SEED),
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / args.name / stamp
    out.mkdir(parents=True)
    (out / "analysis.json").write_text(json.dumps({
        "exploratory": True, "code": code_version(), "argv": sys.argv, "harnesses": names,
        "pairs": [[names[i], names[j]] for i, j in g.pairs(len(names))],
        "tool_probes": tp, "argument_probes": apr, "test_templates": test_t,
        "distances": {k: v.tolist() for k, v in reps.items()},
        "spearman_v2_with_v1": g.spearman(m3v2, m3v1), "spearman_v2_with_b2": g.spearman(m3v2, b2),
        "spearman_v2_with_b4": g.spearman(m3v2, b4),
        "spearman_with_test_dy2": corr, "contrasts": contrasts}, indent=1))
    lines = ["EXPLORATORY (protocol P11): bank v2, specified before reading test outcomes.",
             f"Probes: {len(tp)} tool, {len(apr)} argument; test families: {len(test_t)}",
             f"Spearman M3v2 with M3v1 {g.spearman(m3v2, m3v1):+.3f}, with B2 {g.spearman(m3v2, b2):+.3f}, "
             f"with B4 {g.spearman(m3v2, b4):+.3f}",
             "Spearman with split-half test d_Y^2:"]
    lines += [f"  {k:16} {v:+.3f}" for k, v in corr.items()]
    lines += [f"{k:18} {c['diff']:+.3f}  95% CI [{c['ci95'][0]:+.3f}, {c['ci95'][1]:+.3f}]"
              for k, c in contrasts.items()]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
