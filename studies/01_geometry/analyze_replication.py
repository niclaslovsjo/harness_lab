"""Replication analysis (protocol P12, iteration 06).

    uv run python studies/01_geometry/analyze_replication.py \
        --fingerprints results/fingerprints/20261205T173550Z \
        --fingerprints-v2 results/fingerprints_v2/20261211T021916Z \
        --calibration-dev 'results/04_check_reminder_*/*' \
        --calibration-test 'results/test_*/*' \
        --replication 'results/test2_*/*'

The fingerprints are the frozen ones (unchanged since 2026-12-05). The structural
and few-shot baselines are refitted on the outcomes of the final test (384
episodes on 12 held-out templates): B2r, B2+r, B4r. Primary: M3 - B2r on the
replication templates, with the P9 bootstrap and reading table.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze as a  # noqa: E402
import analyze_bank_v2 as av2  # noqa: E402
from harness_lab import geometry as g  # noqa: E402
from harness_lab.harness import load_harnesses  # noqa: E402
from harness_lab.provenance import code_version  # noqa: E402

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", required=True)
    ap.add_argument("--fingerprints-v2", required=True)
    ap.add_argument("--calibration-dev", required=True)
    ap.add_argument("--calibration-test", required=True)
    ap.add_argument("--replication", required=True)
    ap.add_argument("--name", default="analysis_replication")
    ap.add_argument("--dry-run", action="store_true",
                    help="pipeline check on already used data (not evidence); output marked _DRYRUN")
    args = ap.parse_args()

    panel = load_harnesses(HERE / "configs" / "harnesses")
    names = [h.name for h in panel]
    factors = np.array([[h.factors["memory"], h.factors["instructions"], h.factors["feedback"]]
                        for h in panel])

    T, A, _, _ = a.load_fingerprints(HERE / args.fingerprints, names)
    m3 = g.combined(g.hellinger_pairs([g.fingerprint(t) for t in T]),
                    g.hellinger_pairs([g.fingerprint(x) for x in A]))
    T2, A2, _, _ = av2.ragged_fingerprints(HERE / args.fingerprints_v2, names)
    m3v2 = g.combined(g.hellinger_pairs(T2), g.hellinger_pairs(A2))

    to_panel = lambda n: "H" + n[1:] if n.startswith("C") else n  # noqa: E731
    cal_dev, _, _ = a.load_outcomes(sorted(HERE.glob(args.calibration_dev)), names, rename=to_panel)
    cal_test, _, _ = a.load_outcomes(sorted(HERE.glob(args.calibration_test)), names)
    rep_dirs = sorted(HERE.glob(args.replication))
    for d in rep_dirs:
        if not args.dry_run and json.loads((d / "config.json").read_text()).get("split") != "test2":
            sys.exit(f"{d} is not a replication (test2) run")
    rep, rep_t, _ = a.load_outcomes(rep_dirs, names)

    w_r, b2r = g.b2_learned(factors, g.dy2_split_half(cal_test), a.B2_LAMBDA)
    w_d, b2d = g.b2_learned(factors, g.dy2_split_half(cal_dev), a.B2_LAMBDA)
    reps = {
        "M3_combined": m3, "M3v2_combined": m3v2,
        "B1_hamming": g.b1_hamming(factors),
        "B2r_learned_on_test": b2r, "B2_learned_on_dev": b2d,
        "B2plus_r_gram_on_test": g.b2plus_gram(factors, g.q_hat(cal_test)),
        "B3_textual": g.b3_textual([a.canonical_text(h) for h in panel]),
        "B4r_fewshot_on_test": g.dy_plugin(cal_test),
    }
    y = g.dy2_split_half(rep)
    corr = {k: g.spearman(v, y) for k, v in reps.items()}
    boot = lambda r, b: g.primary_contrast(r, b, rep, n_boot=a.N_BOOT, seed=a.BOOT_SEED)  # noqa: E731
    contrasts = {
        "PRIMARY_M3_minus_B2r": boot(m3, b2r),
        "M3_minus_B4r": boot(m3, reps["B4r_fewshot_on_test"]),
        "M3_minus_B2_dev": boot(m3, b2d),
        "M3v2_minus_M3": boot(m3v2, m3),
    }
    cross = factors[[i for i, _ in g.pairs(8)], 0] != factors[[j for _, j in g.pairs(8)], 0]
    within_cross = {k: g.spearman(v[cross], y[cross]) for k, v in reps.items()}

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / (args.name + ("_DRYRUN" if args.dry_run else "")) / stamp
    out.mkdir(parents=True)
    (out / "analysis.json").write_text(json.dumps({
        "code": code_version(), "argv": sys.argv, "harnesses": names,
        "pairs": [[names[i], names[j]] for i, j in g.pairs(8)], "replication_templates": rep_t,
        "b2r_weights": w_r.tolist(), "b2_dev_weights": w_d.tolist(),
        "distances": {k: v.tolist() for k, v in reps.items()},
        "replication_dy_plugin": g.dy_plugin(rep).tolist(), "replication_dy2_split_half": y.tolist(),
        "spearman_with_replication_dy2": corr, "contrasts": contrasts,
        "spearman_within_cross_memory_pairs": within_cross}, indent=1))
    lines = [f"Replication families: {len(rep_t)}, instances per family: {rep.shape[2]}",
             f"B2r weights (M, I, F), fitted on the final test: {np.round(w_r, 3).tolist()}",
             "Spearman with split-half replication d_Y^2 (all 28 pairs | 16 cross-memory pairs):"]
    lines += [f"  {k:24} {corr[k]:+.3f} | {within_cross[k]:+.3f}" for k in reps]
    lines += [f"{k:22} {c['diff']:+.3f}  95% CI [{c['ci95'][0]:+.3f}, {c['ci95'][1]:+.3f}]"
              f"  (defined {c['n_boot_defined']}/{a.N_BOOT})" for k, c in contrasts.items()]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
