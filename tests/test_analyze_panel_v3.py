"""Cross-fitted primary contrast of iteration 08 on synthetic data with a known answer."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "studies" / "01_geometry"))
import analyze_panel_v3 as ap  # noqa: E402
from harness_lab import geometry as g  # noqa: E402

F = np.array([[0, 0, 1, 1, 0], [1, 0, 0, 1, 1], [0, 1, 1, 0, 1], [1, 1, 0, 0, 0],
              [0, 1, 0, 1, 1], [1, 0, 1, 0, 0], [1, 1, 1, 1, 0], [0, 0, 0, 0, 1]])


def outcomes(latent, rng, n_db=40, k=10, scale=3.0):
    u = rng.normal(size=(n_db, latent.shape[1]))
    p = 1 / (1 + np.exp(-scale * (latent @ u.T)))                 # (harness, database)
    return (rng.random((latent.shape[0], n_db, k)) < p[:, :, None]).astype(float)


def test_behavior_that_is_not_additive_in_switches_wins():
    rng = np.random.default_rng(0)
    z = rng.normal(size=(8, 3))
    out = outcomes(z, rng)
    m3 = np.array([np.linalg.norm(z[i] - z[j]) for i, j in g.pairs(8)])
    r = ap.crossfit_contrast(m3, F, out, n_boot=200)
    assert r["diff"] > 0.2 and r["ci95"][0] > 0


def test_switch_driven_outcomes_favour_the_configuration():
    rng = np.random.default_rng(1)
    out = outcomes(F - 0.5, rng)
    noise = rng.random(28)                                        # a fingerprint unrelated to outcomes
    r = ap.crossfit_contrast(noise, F, out, n_boot=200)
    assert r["diff"] < -0.2 and r["ci95"][1] < 0


def test_folds_alternate_and_cover_all_databases():
    f0, f1 = ap.folds(40)
    assert len(f0) == len(f1) == 20 and set(f0) | set(f1) == set(range(40)) and not set(f0) & set(f1)


def test_load_fingerprints_ignores_harnesses_outside_the_panel(tmp_path):
    import json
    import analyze as a
    recs = [{"harness": h, "probe_id": p, "tool": {"probs": [0.5, 0.5]}}
            for h in ("A", "B", "C") for p in ("P1", "P2")]
    (tmp_path / "measurements.jsonl").write_text("\n".join(map(json.dumps, recs)))
    T, A, probes, _ = a.load_fingerprints(tmp_path, ["C", "A"])
    assert len(T) == 2 and probes == ["P1", "P2"] and T[0].shape == (2, 2)


def test_constant_configuration_baseline_counts_as_no_information():
    y = np.arange(28, dtype=float)
    assert ap.rho_config(np.zeros(28), y) == 0.0
    assert abs(ap.rho_config(y, y) - 1.0) < 1e-12
