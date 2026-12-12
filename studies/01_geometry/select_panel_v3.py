"""Choose panel v3 from the 32 candidates by the rule of iteration 08 (probes only).

    uv run python studies/01_geometry/select_panel_v3.py \
        --fingerprints results/fingerprints_v3_candidates/<timestamp>

For a set S of 8 candidates: d = fingerprint distances (M3, bank v1) of its 28
pairs, X = which switches differ in each pair. The configuration model is fitted
to the fingerprint distances as B2 is fitted to outcomes (NNLS on d^2, lambda = 1);
the agreement a(S) = Spearman(d, Xw). The panel is the admissible S (every switch
on in >= 2 and off in >= 2 harnesses) with the lowest a(S): 100,000 random sets
(seed 0), then single swaps until no swap lowers a(S). Ties: alphabetical names.
Writes panel_v3.json and copies the chosen files to configs/harnesses_v3/.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze as a  # noqa: E402
import make_panel_v3 as mp  # noqa: E402
from harness_lab import geometry as g  # noqa: E402
from harness_lab.harness import load_harnesses  # noqa: E402

HERE = Path(__file__).parent
N_RANDOM, SEED, PANEL_SIZE, MIN_EACH_LEVEL, LEVERAGE_MAX = 100_000, 0, 8, 2, 0.8


def distance_matrix(fp_dir: Path, names: list[str]) -> np.ndarray:
    T, A, _, _ = a.load_fingerprints(fp_dir, names)
    d = g.combined(g.hellinger_pairs([g.fingerprint(t) for t in T]),
                   g.hellinger_pairs([g.fingerprint(x) for x in A]))
    n = len(names)
    m = np.zeros((n, n))
    for (i, j), v in zip(g.pairs(n), d):
        m[i, j] = m[j, i] = v
    return m


def agreement(idx, dm: np.ndarray, F: np.ndarray) -> float:
    idx = sorted(idx)
    d = np.array([dm[idx[i], idx[j]] for i, j in g.pairs(len(idx))])
    X = g.factor_differences(F[idx])
    w = g.nnls_shrunk(X, d ** 2, a.B2_LAMBDA)
    r = g.spearman(d, X @ w)
    return 1.0 if np.isnan(r) else r


def admissible(idx, F: np.ndarray) -> bool:
    on = F[list(idx)].sum(0)
    return bool(np.all(on >= MIN_EACH_LEVEL) and np.all(len(idx) - on >= MIN_EACH_LEVEL))


def select(dm: np.ndarray, F: np.ndarray, names: list[str], n_random=N_RANDOM, seed=SEED):
    key = lambda s: (agreement(s, dm, F), [names[i] for i in sorted(s)])  # noqa: E731
    rng = np.random.default_rng(seed)
    n = len(names)
    best, best_key, tried = None, None, 0
    while tried < n_random:
        s = tuple(sorted(rng.choice(n, PANEL_SIZE, replace=False).tolist()))
        if not admissible(s, F):
            continue
        tried += 1
        k = key(s)
        if best_key is None or k < best_key:
            best, best_key = s, k
    improved = True
    while improved:
        improved = False
        cands = []
        for out in best:
            for inn in range(n):
                if inn in best:
                    continue
                s = tuple(sorted([x for x in best if x != out] + [inn]))
                if admissible(s, F):
                    cands.append((key(s), s))
        if cands:
            k, s = min(cands)
            if k < best_key:
                best, best_key, improved = s, k, True
    return list(best), best_key[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fingerprints", required=True)
    ap.add_argument("--n-random", type=int, default=N_RANDOM)
    args = ap.parse_args()
    cands = load_harnesses(mp.OUT)
    names = [h.name for h in cands]
    F = np.array([[h.factors[s] for s in mp.SWITCHES] for h in cands])
    dm = distance_matrix(HERE / args.fingerprints, names)
    rng = np.random.default_rng(SEED + 1)
    typical = []
    while len(typical) < 2000:
        s = tuple(rng.choice(len(names), PANEL_SIZE, replace=False).tolist())
        if admissible(s, F):
            typical.append(agreement(s, dm, F))
    chosen, score = select(dm, F, names, args.n_random)
    panel = [names[i] for i in chosen]
    out = HERE / "configs" / "harnesses_v3"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for n in panel:
        shutil.copy(mp.OUT / f"{n}.yaml", out / f"{n}.yaml")
    rec = {"fingerprints": args.fingerprints, "rule": "iterations/08_decisive_panel.md",
           "n_random": args.n_random, "seed": SEED, "panel": panel, "agreement": score,
           "leverage_check_passes": score <= LEVERAGE_MAX,
           "agreement_of_random_admissible_panels": {
               "median": float(np.median(typical)), "p05": float(np.percentile(typical, 5)),
               "p95": float(np.percentile(typical, 95))},
           "switches": mp.SWITCHES,
           "switch_counts_on": dict(zip(mp.SWITCHES, F[chosen].sum(0).tolist()))}
    (HERE / "panel_v3.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
