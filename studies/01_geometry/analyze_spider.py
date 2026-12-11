"""Spider analysis (iteration 07): reliability gate first, then the comparison.

    uv run python studies/01_geometry/analyze_spider.py \
        --fingerprints results/fingerprints/20261205T173550Z \
        --fingerprints-v2 results/fingerprints_v2/20261211T021916Z \
        --calibration 'results/test_*/*' 'results/test2_*/*' \
        --spider 'results/spider_main/*'

Families are Spider databases, instances are questions (k per database).
1. Gate: is the outcome geometry reliable? Split the databases at random into two
   halves (GATE_SPLITS times), compute the plug-in outcome distances in each half,
   correlate (Spearman), average, and step up to the full set with Spearman-Brown:
   reliability = 2r / (1 + r).
2. Comparison: the P9 statistics on the Spider outcomes: Spearman of each
   representation with split-half d_Y^2, primary contrast M3 - B2c with the
   family bootstrap (databases resampled).
Baselines are fitted on all 24 held-out templates already run (final test and
replication, 768 episodes): B2c, B2+c, B4c. Episodes with failure_type "error"
count as failures (and are reported).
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
GATE_SPLITS, GATE_SEED, GATE_THRESHOLD = 1000, 0, 0.8


def gate(outcomes: np.ndarray, n_splits: int = GATE_SPLITS, seed: int = GATE_SEED) -> dict:
    t = outcomes.shape[1]
    rng = np.random.default_rng(seed)
    rs = []
    for _ in range(n_splits):
        perm = rng.permutation(t)
        h1, h2 = perm[: t // 2], perm[t // 2: 2 * (t // 2)]
        r = g.spearman(g.dy_plugin(outcomes, families=h1), g.dy_plugin(outcomes, families=h2))
        if not np.isnan(r):
            rs.append(r)
    r = float(np.mean(rs)) if rs else float("nan")
    rel = 2 * r / (1 + r) if rs and r > -1 else float("nan")
    return {"half_agreement": r, "reliability_full": rel, "n_defined": len(rs),
            "passes": bool(rel >= GATE_THRESHOLD)}


def bootstrap_rho(rep: np.ndarray, outcomes: np.ndarray, n_boot: int, seed: int) -> dict:
    t = outcomes.shape[1]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        r = g.spearman(rep, g.dy2_split_half(outcomes, families=rng.integers(0, t, size=t)))
        if not np.isnan(r):
            vals.append(r)
    return {"rho": g.spearman(rep, g.dy2_split_half(outcomes)),
            "ci95": tuple(np.percentile(vals, [2.5, 97.5]).tolist()) if vals else (float("nan"),) * 2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", required=True)
    ap.add_argument("--fingerprints-v2", required=True)
    ap.add_argument("--calibration", nargs="+", required=True)
    ap.add_argument("--spider", required=True)
    ap.add_argument("--name", default="analysis_spider")
    ap.add_argument("--pilot", action="store_true", help="pipeline check on the pilot (not evidence)")
    args = ap.parse_args()

    panel = load_harnesses(HERE / "configs" / "harnesses")
    names = [h.name for h in panel]
    factors = np.array([[h.factors["memory"], h.factors["instructions"], h.factors["feedback"]] for h in panel])

    T, A, _, _ = a.load_fingerprints(HERE / args.fingerprints, names)
    m3 = g.combined(g.hellinger_pairs([g.fingerprint(t) for t in T]),
                    g.hellinger_pairs([g.fingerprint(x) for x in A]))
    T2, A2, _, _ = av2.ragged_fingerprints(HERE / args.fingerprints_v2, names)
    m3v2 = g.combined(g.hellinger_pairs(T2), g.hellinger_pairs(A2))

    cal_dirs = sorted(d for pat in args.calibration for d in HERE.glob(pat))
    cal, cal_t, _ = a.load_outcomes(cal_dirs, names)
    sp_dirs = sorted(HERE.glob(args.spider))
    for d in sp_dirs:
        split = json.loads((d / "config.json").read_text())["split"]
        if split != ("pilot" if args.pilot else "main"):
            sys.exit(f"{d} is a {split} run")
    sp, sp_t, sp_seeds = a.load_outcomes(sp_dirs, names)
    eps = [json.loads(line) for d in sp_dirs for line in open(d / "episodes.jsonl")]
    n_err = sum(e.get("failure_type") == "error" for e in eps)

    w, b2c = g.b2_learned(factors, g.dy2_split_half(cal), a.B2_LAMBDA)
    reps = {
        "M3_combined": m3, "M3v2_combined": m3v2,
        "B1_hamming": g.b1_hamming(factors),
        "B2c_learned": b2c,
        "B2plus_c_gram": g.b2plus_gram(factors, g.q_hat(cal)),
        "B3_textual": g.b3_textual([a.canonical_text(h) for h in panel]),
        "B4c_fewshot": g.dy_plugin(cal),
    }
    gt = gate(sp)
    y = g.dy2_split_half(sp)
    corr = {k: g.spearman(v, y) for k, v in reps.items()}
    boot = lambda r, b: g.primary_contrast(r, b, sp, n_boot=a.N_BOOT, seed=a.BOOT_SEED)  # noqa: E731
    contrasts = {
        "PRIMARY_M3_minus_B2c": boot(m3, b2c),
        "M3_minus_B4c": boot(m3, reps["B4c_fewshot"]),
        "M3_minus_B1": boot(m3, reps["B1_hamming"]),
        "M3v2_minus_M3": boot(m3v2, m3),
    }
    m3_alone = bootstrap_rho(m3, sp, a.N_BOOT, a.BOOT_SEED)
    cross = factors[[i for i, _ in g.pairs(8)], 0] != factors[[j for _, j in g.pairs(8)], 0]
    within_cross = {k: g.spearman(v[cross], y[cross]) for k, v in reps.items()}
    q = g.q_hat(sp)                                       # (harness, database)
    per_task = sp.reshape(8, -1)
    discriminating = float(np.mean(per_task.min(0) != per_task.max(0)))

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / (args.name + ("_PILOT" if args.pilot else "")) / stamp
    out.mkdir(parents=True)
    (out / "analysis.json").write_text(json.dumps({
        "code": code_version(), "argv": sys.argv, "harnesses": names,
        "pairs": [[names[i], names[j]] for i, j in g.pairs(8)],
        "spider_databases": sp_t, "questions_per_database": sp.shape[2], "n_episodes": len(eps),
        "n_error_episodes": n_err, "calibration_templates": cal_t, "b2c_weights": w.tolist(),
        "success_rate_per_harness": dict(zip(names, sp.reshape(8, -1).mean(1).tolist())),
        "share_of_discriminating_tasks": discriminating,
        "gate": gt, "distances": {k: v.tolist() for k, v in reps.items()},
        "spider_dy_plugin": g.dy_plugin(sp).tolist(), "spider_dy2_split_half": y.tolist(),
        "spearman_with_spider_dy2": corr, "m3_alone": m3_alone, "contrasts": contrasts,
        "spearman_within_cross_memory_pairs": within_cross, "q_hat": q.tolist()}, indent=1))
    lines = [f"Spider: {len(sp_t)} databases x {sp.shape[2]} questions x 8 harnesses = {len(eps)} episodes "
             f"({n_err} errors)",
             "Success rate per harness: " + ", ".join(f"{n} {v:.2f}" for n, v in
                                                      zip(names, sp.reshape(8, -1).mean(1))),
             f"Tasks where the harnesses disagree: {discriminating:.0%}",
             f"GATE: half agreement {gt['half_agreement']:+.3f}, reliability {gt['reliability_full']:.3f} "
             f"-> {'PASSES' if gt['passes'] else 'FAILS'} (threshold {GATE_THRESHOLD})",
             f"B2c weights (M, I, F): {np.round(w, 3).tolist()}",
             "Spearman with split-half Spider d_Y^2 (all 28 pairs | 16 cross-memory pairs):"]
    lines += [f"  {k:16} {corr[k]:+.3f} | {within_cross[k]:+.3f}" for k in reps]
    lines += [f"M3 alone: {m3_alone['rho']:+.3f}  95% CI [{m3_alone['ci95'][0]:+.3f}, {m3_alone['ci95'][1]:+.3f}]"]
    lines += [f"{k:22} {c['diff']:+.3f}  95% CI [{c['ci95'][0]:+.3f}, {c['ci95'][1]:+.3f}]"
              f"  (defined {c['n_boot_defined']}/{a.N_BOOT})" for k, c in contrasts.items()]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
