"""The reliability gate of iteration 07 on synthetic outcomes with a known answer."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "studies" / "01_geometry"))
from analyze_spider import gate  # noqa: E402


def synthetic(structure: float, n_db=40, k=6, seed=0):
    """8 harnesses; success probability = 0.5 + structure * (harness ability - 0.5)."""
    rng = np.random.default_rng(seed)
    ability = np.linspace(0, 1, 8)[:, None, None]
    difficulty = rng.random((1, n_db, k))
    p = np.clip(0.5 + structure * (ability - difficulty), 0, 1)
    return (rng.random((8, n_db, k)) < p).astype(float)


def test_gate_passes_on_a_strong_stable_structure():
    g = gate(synthetic(structure=1.0), n_splits=200)
    assert g["passes"] and g["reliability_full"] > 0.8


def test_gate_fails_on_pure_noise():
    g = gate(synthetic(structure=0.0), n_splits=200)
    assert not g["passes"] and g["reliability_full"] < 0.5


def test_gate_fails_on_too_few_databases():
    g = gate(synthetic(structure=0.4, n_db=6, k=2), n_splits=200)
    assert not g["passes"]
