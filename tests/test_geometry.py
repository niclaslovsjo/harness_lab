"""Distances and analysis functions on small hand-checkable cases."""
import numpy as np
import pytest

from harness_lab import geometry as g


def test_hellinger_extremes():
    a = g.fingerprint(np.array([[1, 0, 0, 0], [0.5, 0.5, 0, 0]]))
    b = g.fingerprint(np.array([[0, 1, 0, 0], [0.5, 0.5, 0, 0]]))
    assert np.isclose(np.linalg.norm(a), 1)
    d = g.hellinger_pairs([a, b, a])
    assert np.allclose(d, [np.sqrt(0.5), 0, np.sqrt(0.5)])  # one of two probes disjoint
    with pytest.raises(ValueError):
        g.fingerprint(np.array([[0.5, 0.4, 0, 0]]))


def test_combined():
    assert np.isclose(g.combined(np.array([1.0]), np.array([0.0]))[0], np.sqrt(0.5))


def test_outcome_distances():
    o = np.zeros((2, 2, 2)); o[0] = 1          # harness 0 always succeeds, harness 1 never
    assert np.allclose(g.dy_plugin(o), [1.0]) and np.allclose(g.dy2_split_half(o), [1.0])
    o2 = np.zeros((2, 1, 2)); o2[0, 0] = [1, 0]  # pure noise in one harness
    assert np.isclose(g.dy2_split_half(o2)[0], 0.0) and g.dy_plugin(o2)[0] > 0


def test_split_half_is_unbiased_on_simulation():
    rng = np.random.default_rng(0)
    q = np.array([[0.2, 0.8, 0.5], [0.6, 0.8, 0.1]])
    true = np.mean((q[0] - q[1]) ** 2)
    est = [g.dy2_split_half(rng.random((2, 3, 4)) < q[:, :, None])[0] for _ in range(4000)]
    assert abs(np.mean(est) - true) < 0.01


def test_factor_baselines():
    f = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 1]])
    assert np.allclose(g.b1_hamming(f), [1 / 3, 2 / 3, 1.0])
    X = g.factor_differences(np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)]))
    y = X @ np.array([0.5, 0.2, 0.0])
    w = g.nnls_shrunk(X, y, lam=0.0)
    assert np.allclose(w, [0.5, 0.2, 0.0], atol=1e-9)
    w_neg = g.nnls_shrunk(X, X @ np.array([0.5, -0.3, 0.1]), lam=0.0)
    assert np.all(w_neg >= 0) and w_neg[1] == 0
    w_shrunk = g.nnls_shrunk(X, y, lam=1e6)
    assert np.allclose(w_shrunk, w_shrunk.mean(), atol=1e-3)


def test_gram_baseline_sees_cross_terms():
    # Additive profiles that are not orthogonal: same-direction pair farther than opposite.
    f = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
    vM, vI = np.array([1.0, 1.0]), np.array([0.0, 1.0])
    q = np.array([a * vM + b * vI for a, b in f])
    d = dict(zip(g.pairs(4), g.b2plus_gram(f, q)))
    true = {p: np.mean((q[p[0]] - q[p[1]]) ** 2) for p in g.pairs(4)}
    assert all(np.isclose(d[p], true[p]) for p in true)
    assert d[(0, 3)] > d[(1, 2)]


def test_textual():
    d = g.b3_textual(["memory full window", "memory full window", "instructions strategy"])
    assert np.isclose(d[0], 0) and d[1] > 0.5


def test_spearman_and_ties():
    assert np.isclose(g.spearman(np.array([1, 2, 3]), np.array([10, 20, 30])), 1)
    assert np.isnan(g.spearman(np.array([1, 1, 1]), np.array([1, 2, 3])))
    assert np.allclose(g.ranks(np.array([5, 1, 5])), [1.5, 0, 1.5])


def test_primary_contrast_runs():
    rng = np.random.default_rng(1)
    o = (rng.random((4, 6, 2)) < 0.5).astype(float)
    y = g.dy2_split_half(o)
    res = g.primary_contrast(y, np.arange(6.0), o, n_boot=200)
    assert np.isclose(res["rho_rep"], 1.0) and res["n_boot_defined"] + res["n_boot_undefined"] == 200
