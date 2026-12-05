"""Distances and the primary analysis of Study 01 (README sections 6-7).

Pure numpy, so the analysis has no dependencies beyond the inference stack.
All functions take explicit arrays; nothing here reads files or runs a model.

Conventions: harnesses are indexed 0..N-1; a "pair vector" lists the N(N-1)/2
pairs in the order of `pairs(N)`; outcome arrays have shape (N, T, S) =
harness x task family (template) x instance (seed), with values in [0, 1].
"""
from __future__ import annotations

from itertools import combinations
import re

import numpy as np


def pairs(n: int) -> list[tuple[int, int]]:
    return list(combinations(range(n), 2))


# --- Behavioral representations (M1-M3) ---------------------------------------------
def fingerprint(dists: np.ndarray) -> np.ndarray:
    """(J, K) rows summing to one -> vec(sqrt(P)) / sqrt(J)."""
    d = np.asarray(dists, dtype=float)
    if not np.allclose(d.sum(axis=1), 1.0, atol=1e-6):
        raise ValueError("each probe distribution must sum to one")
    return np.sqrt(d).ravel() / np.sqrt(d.shape[0])


def hellinger_pairs(fps: list[np.ndarray]) -> np.ndarray:
    """Pair vector of d = ||z_i - z_j|| / sqrt(2)."""
    return np.array([np.linalg.norm(fps[i] - fps[j]) / np.sqrt(2) for i, j in pairs(len(fps))])


def combined(d_tool: np.ndarray, d_arg: np.ndarray) -> np.ndarray:
    return np.sqrt(0.5 * d_tool**2 + 0.5 * d_arg**2)


# --- Outcome distances -------------------------------------------------------------
def q_hat(outcomes: np.ndarray, instances=None) -> np.ndarray:
    """(N, T, S) -> (N, T) mean success per task family over the chosen instances."""
    o = np.asarray(outcomes, dtype=float)
    return o.mean(axis=2) if instances is None else o[:, :, instances].mean(axis=2)


def dy_plugin(outcomes: np.ndarray, families=None) -> np.ndarray:
    """Pair vector of the plug-in d_Y (descriptive)."""
    q = q_hat(outcomes)
    if families is not None:
        q = q[:, families]
    return np.array([np.sqrt(np.mean((q[i] - q[j]) ** 2)) for i, j in pairs(q.shape[0])])


def dy2_split_half(outcomes: np.ndarray, families=None) -> np.ndarray:
    """Pair vector of the split-half estimate of d_Y^2 (README section 7).

    Halves are the first and second half of the instances of each family.
    Instances are independent task instances (different seeds), so the halves
    are independent. Values can be negative; they are not truncated.
    """
    o = np.asarray(outcomes, dtype=float)
    s = o.shape[2]
    if s < 2 or s % 2:
        raise ValueError("need an even number (>= 2) of instances per family")
    q1, q2 = q_hat(o, list(range(s // 2))), q_hat(o, list(range(s // 2, s)))
    if families is not None:
        q1, q2 = q1[:, families], q2[:, families]
    return np.array([np.mean((q1[i] - q1[j]) * (q2[i] - q2[j])) for i, j in pairs(o.shape[0])])


# --- Baselines ---------------------------------------------------------------------
def factor_differences(factors: np.ndarray) -> np.ndarray:
    """(N, K) binary factor matrix -> (pairs, K) absolute differences."""
    f = np.asarray(factors)
    return np.array([np.abs(f[i] - f[j]) for i, j in pairs(len(f))], dtype=float)


def b1_hamming(factors: np.ndarray) -> np.ndarray:
    return factor_differences(factors).mean(axis=1)


def nnls_shrunk(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """argmin_w ||y - Xw||^2 + lam * ||w - mean(w)||^2 subject to w >= 0.

    Shrinks the weights towards a common weight (README: "shrinking coefficients
    toward a common weight"). Solved exactly by enumerating active sets, which
    is cheap for the three factors of Study 01.
    """
    k = X.shape[1]
    C = np.eye(k) - np.ones((k, k)) / k          # w - mean(w) = C w
    A = X.T @ X + lam * C.T @ C
    b = X.T @ y
    best, best_loss = np.zeros(k), float(y @ y)
    for mask in range(1, 2**k):
        idx = [i for i in range(k) if mask >> i & 1]
        try:
            w_s = np.linalg.solve(A[np.ix_(idx, idx)], b[idx])
        except np.linalg.LinAlgError:
            continue
        if np.any(w_s < 0):
            continue
        w = np.zeros(k); w[idx] = w_s
        loss = float(np.sum((y - X @ w) ** 2) + lam * np.sum((C @ w) ** 2))
        if loss < best_loss - 1e-12:
            best, best_loss = w, loss
    return best


def b2_learned(factors: np.ndarray, calib_dy2: np.ndarray, lam: float) -> tuple[np.ndarray, np.ndarray]:
    """(weights, pair vector of the weighted structural score sum_k w_k |delta_k|)."""
    X = factor_differences(factors)
    w = nnls_shrunk(X, np.asarray(calib_dy2, dtype=float), lam)
    return w, X @ w


def effect_profiles(factors: np.ndarray, q: np.ndarray) -> np.ndarray:
    """(K, T) average effect of switching each factor from 0 to 1, per task family,
    over all harness pairs that differ only in that factor."""
    f = np.asarray(factors)
    q = np.asarray(q, dtype=float)
    prof = []
    for k in range(f.shape[1]):
        diffs = []
        for i, j in pairs(len(f)):
            if np.sum(f[i] != f[j]) == 1 and f[i, k] != f[j, k]:
                lo, hi = (i, j) if f[i, k] == 0 else (j, i)
                diffs.append(q[hi] - q[lo])
        prof.append(np.mean(diffs, axis=0))
    return np.array(prof)


def b2plus_gram(factors: np.ndarray, calib_q: np.ndarray) -> np.ndarray:
    """Pair vector of delta^T G delta / T with signed factor differences delta and
    G the Gram matrix of calibration effect profiles (progress report, section 3.4)."""
    f = np.asarray(factors, dtype=float)
    v = effect_profiles(factors, calib_q)
    G = v @ v.T / v.shape[1]
    return np.array([(f[j] - f[i]) @ G @ (f[j] - f[i]) for i, j in pairs(len(f))])


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return words + [a + " " + b for a, b in zip(words, words[1:])]


def b3_textual(texts: list[str]) -> np.ndarray:
    """Pair vector of cosine distances between TF-IDF vectors (word unigrams and
    bigrams, smooth idf) of the canonical harness specifications."""
    docs = [tokens(t) for t in texts]
    vocab = sorted({w for d in docs for w in d})
    ix = {w: i for i, w in enumerate(vocab)}
    tf = np.zeros((len(docs), len(vocab)))
    for r, d in enumerate(docs):
        for w in d:
            tf[r, ix[w]] += 1
    df = (tf > 0).sum(axis=0)
    idf = np.log((1 + len(docs)) / (1 + df)) + 1
    v = tf * idf
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return np.array([1 - float(v[i] @ v[j]) for i, j in pairs(len(docs))])


# --- Primary analysis --------------------------------------------------------------
def ranks(x: np.ndarray) -> np.ndarray:
    """Average ranks (ties share the mean rank)."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(len(x), dtype=float)
    for v in np.unique(x):
        m = x == v
        r[m] = r[m].mean()
    return r


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Spearman rank correlation; NaN if either vector is constant (undefined)."""
    ra, rb = ranks(a), ranks(b)
    if np.all(ra == ra[0]) or np.all(rb == rb[0]):
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def primary_contrast(rep: np.ndarray, base: np.ndarray, outcomes: np.ndarray,
                     n_boot: int = 2000, seed: int = 0) -> dict:
    """Spearman(rep, d_Y^2) - Spearman(base, d_Y^2), with a family bootstrap.

    Task families (templates) are resampled with replacement jointly for all
    harnesses, and the split-half d_Y^2 is re-estimated; the representations are
    held fixed (README: uncertainty conditional on frozen fingerprints and
    fitted calibration baselines).
    """
    t = outcomes.shape[1]
    y = dy2_split_half(outcomes)
    est = {"rho_rep": spearman(rep, y), "rho_base": spearman(base, y)}
    est["diff"] = est["rho_rep"] - est["rho_base"]
    rng = np.random.default_rng(seed)
    boots, undefined = [], 0
    for _ in range(n_boot):
        fam = rng.integers(0, t, size=t)
        yb = dy2_split_half(outcomes, families=fam)
        d = spearman(rep, yb) - spearman(base, yb)
        if np.isnan(d):
            undefined += 1
        else:
            boots.append(d)
    est["ci95"] = (tuple(np.percentile(boots, [2.5, 97.5]).tolist()) if boots else (float("nan"),) * 2)
    est["n_boot_defined"], est["n_boot_undefined"] = len(boots), undefined
    return est
