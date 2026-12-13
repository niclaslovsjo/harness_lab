"""Panel v3 analysis (iteration 08): gate first, then fingerprint vs. configuration.

    uv run python studies/01_geometry/analyze_panel_v3.py \
        --fingerprints results/fingerprints_v3_candidates/<timestamp> \
        --spider 'results/spider_v3_main/*'

Q8.0 gate as in iteration 07. Q8.1 (primary): the configuration baseline B2 is
cross-fitted on Spider: databases sorted by name, alternating into two folds; for
each fold, B2 weights (NNLS, lambda = 1, on split-half d_Y^2) come from the other
fold, and Spearman(M3, d_Y^2) - Spearman(B2, d_Y^2) is computed on this fold. The
statistic is the mean of the two folds; the 95 % CI resamples databases within each
fold (2,000 times, seed 0) and refits the weights every time.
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
import analyze_spider as asp  # noqa: E402
import make_panel_v3 as mp  # noqa: E402
from harness_lab import geometry as g  # noqa: E402
from harness_lab.harness import load_harnesses  # noqa: E402
from harness_lab.provenance import code_version  # noqa: E402

HERE = Path(__file__).parent
PANEL_DIR = HERE / "configs" / "harnesses_v3"


def folds(n_db: int) -> list[np.ndarray]:
    return [np.arange(0, n_db, 2), np.arange(1, n_db, 2)]


def rho_config(b2: np.ndarray, y: np.ndarray) -> float:
    """Spearman of the configuration baseline; 0 if all its weights are zero.

    Fixed before the main run (protocol P14, 2026-12-13): when NNLS finds no positive
    switch weight, B2 predicts the same distance for every pair, which carries no
    ranking information, so its rank correlation is taken as 0 instead of undefined."""
    if np.ptp(b2) == 0:
        return 0.0
    return g.spearman(b2, y)


def crossfit_once(rep: np.ndarray, F: np.ndarray, parts: list[np.ndarray]) -> dict:
    """parts = outcome arrays (N, T_f, S) of the two folds."""
    out = {"diff_per_fold": [], "rho_rep": [], "rho_b2": [], "weights": []}
    for f in (0, 1):
        w, b2 = g.b2_learned(F, g.dy2_split_half(parts[1 - f]), a.B2_LAMBDA)
        y = g.dy2_split_half(parts[f])
        r_rep, r_b2 = g.spearman(rep, y), rho_config(b2, y)
        out["rho_rep"].append(r_rep)
        out["rho_b2"].append(r_b2)
        out["diff_per_fold"].append(r_rep - r_b2)
        out["weights"].append(w.tolist())
    out["diff"] = float(np.mean(out["diff_per_fold"]))
    return out


def crossfit_contrast(rep: np.ndarray, F: np.ndarray, outcomes: np.ndarray,
                      n_boot: int = a.N_BOOT, seed: int = a.BOOT_SEED) -> dict:
    fo = folds(outcomes.shape[1])
    est = crossfit_once(rep, F, [outcomes[:, ix] for ix in fo])
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        parts = [outcomes[:, rng.choice(ix, size=len(ix), replace=True)] for ix in fo]
        d = crossfit_once(rep, F, parts)["diff"]
        if not np.isnan(d):
            vals.append(d)
    est["ci95"] = tuple(np.percentile(vals, [2.5, 97.5]).tolist()) if vals else (float("nan"),) * 2
    est["n_boot_defined"] = len(vals)
    return est


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", required=True, help="candidate fingerprints (bank v1)")
    ap.add_argument("--spider", required=True)
    ap.add_argument("--name", default="analysis_panel_v3")
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args()

    panel = load_harnesses(PANEL_DIR)
    names = [h.name for h in panel]
    F = np.array([[h.factors[s] for s in mp.SWITCHES] for h in panel])
    T, A, _, _ = a.load_fingerprints(HERE / args.fingerprints, names)
    m3 = g.combined(g.hellinger_pairs([g.fingerprint(t) for t in T]),
                    g.hellinger_pairs([g.fingerprint(x) for x in A]))

    sp_dirs = sorted(HERE.glob(args.spider))
    for d in sp_dirs:
        cfg = json.loads((d / "config.json").read_text())
        if cfg["split"] != ("pilot" if args.pilot else "main") or cfg.get("panel") != "v3":
            sys.exit(f"{d} is not a panel v3 {'pilot' if args.pilot else 'main'} run")
    sp, sp_t, _ = a.load_outcomes(sp_dirs, names)
    eps = [json.loads(line) for d in sp_dirs for line in open(d / "episodes.jsonl")]
    n_err = sum(e.get("failure_type") == "error" for e in eps)

    y = g.dy2_split_half(sp)
    b1 = g.b1_hamming(F)
    b3 = g.b3_textual([a.canonical_text(h) for h in panel])
    w_in, b2_in = g.b2_learned(F, y, a.B2_LAMBDA)
    gt = asp.gate(sp)
    primary = crossfit_contrast(m3, F, sp)
    m3_alone = asp.bootstrap_rho(m3, sp, a.N_BOOT, a.BOOT_SEED)
    boot = lambda r, b: g.primary_contrast(r, b, sp, n_boot=a.N_BOOT, seed=a.BOOT_SEED)  # noqa: E731
    contrasts = {"M3_minus_B1": boot(m3, b1), "M3_minus_B3": boot(m3, b3),
                 "M3_minus_B2_in_sample": boot(m3, b2_in)}
    corr = {"M3": g.spearman(m3, y), "B1": g.spearman(b1, y), "B3": g.spearman(b3, y),
            "B2_in_sample": g.spearman(b2_in, y)}
    succ = sp.reshape(len(names), -1).mean(1)
    effects = {s: float(sp[F[:, k] == 1].mean() - sp[F[:, k] == 0].mean()) for k, s in enumerate(mp.SWITCHES)}
    per_task = sp.reshape(len(names), -1)
    discriminating = float(np.mean(per_task.min(0) != per_task.max(0)))

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / (args.name + ("_PILOT" if args.pilot else "")) / stamp
    out.mkdir(parents=True)
    (out / "analysis.json").write_text(json.dumps({
        "code": code_version(), "argv": sys.argv, "harnesses": names, "switches": mp.SWITCHES,
        "factors": F.tolist(), "pairs": [[names[i], names[j]] for i, j in g.pairs(len(names))],
        "spider_databases": sp_t, "questions_per_database": sp.shape[2], "n_episodes": len(eps),
        "n_error_episodes": n_err, "success_rate_per_harness": dict(zip(names, succ.tolist())),
        "switch_effects_on_success": effects, "share_of_discriminating_tasks": discriminating,
        "gate": gt, "primary_crossfit_M3_minus_B2": primary, "m3_alone": m3_alone,
        "contrasts": contrasts, "spearman_with_spider_dy2": corr, "b2_in_sample_weights": w_in.tolist(),
        "distances": {"M3": m3.tolist(), "B1": b1.tolist(), "B3": b3.tolist(), "B2_in_sample": b2_in.tolist()},
        "spider_dy_plugin": g.dy_plugin(sp).tolist(), "spider_dy2_split_half": y.tolist()}, indent=1))
    lines = [f"Panel v3 on Spider: {len(sp_t)} databases x {sp.shape[2]} questions x {len(names)} harnesses = "
             f"{len(eps)} episodes ({n_err} errors)",
             "Success per harness: " + ", ".join(f"{n} {v:.2f}" for n, v in zip(names, succ)),
             "Switch effects on success: " + ", ".join(f"{k} {v:+.3f}" for k, v in effects.items()),
             f"Tasks where the harnesses disagree: {discriminating:.0%}",
             f"GATE: half agreement {gt['half_agreement']:+.3f}, reliability {gt['reliability_full']:.3f} "
             f"-> {'PASSES' if gt['passes'] else 'FAILS'} (threshold {asp.GATE_THRESHOLD})",
             f"PRIMARY (cross-fitted) M3 - B2: {primary['diff']:+.3f}  95% CI [{primary['ci95'][0]:+.3f}, "
             f"{primary['ci95'][1]:+.3f}]  (folds: M3 {np.round(primary['rho_rep'], 3).tolist()}, "
             f"B2 {np.round(primary['rho_b2'], 3).tolist()}; defined {primary['n_boot_defined']}/{a.N_BOOT})",
             f"M3 alone: {m3_alone['rho']:+.3f}  95% CI [{m3_alone['ci95'][0]:+.3f}, {m3_alone['ci95'][1]:+.3f}]",
             "Spearman with split-half Spider d_Y^2: " + ", ".join(f"{k} {v:+.3f}" for k, v in corr.items())]
    lines += [f"{k:24} {c['diff']:+.3f}  95% CI [{c['ci95'][0]:+.3f}, {c['ci95'][1]:+.3f}]" for k, c in contrasts.items()]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
