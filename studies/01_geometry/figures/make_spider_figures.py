"""Draw the figures of spider_result.md (iteration 07) as plain SVG.

    uv run python studies/01_geometry/figures/make_spider_figures.py

Spider numbers are read from the latest results/analysis_spider/<timestamp>/analysis.json.
Final-test and replication numbers are copied from final_test.md and iterations/06_replication.md
(the same values as in make_figures.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from make_figures import BLUE, GREEN, GRID, INK, MUTED, ORANGE, svg, text  # noqa: E402

PURPLE, GREY = "#7c3aed", "#9ca3af"
ANALYSIS = json.loads(sorted((HERE.parent / "results" / "analysis_spider").glob("*/analysis.json"))[-1].read_text())


# ---------------------------------------------------------------- yardstick
def yardstick():
    g = ANALYSIS["gate"]
    rows = [("Replication: two halves of 6 templates", 0.18, ORANGE),
            ("Spider: two halves of 20 databases", g["half_agreement"], BLUE),
            ("Spider: all 40 databases (stepped up)", g["reliability_full"], GREEN)]
    W, left, top, bar, scale = 820, 300, 84, 34, 460
    H = top + len(rows) * (bar + 14) + 46
    b = [text(24, 34, "Is the answer key stable?", 17, weight="bold"),
         text(24, 56, "Agreement between two independent halves of the tasks on how different the harness pairs are",
              12, MUTED)]
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        x = left + v * scale
        b.append(f"<line x1='{x}' y1='{top - 6}' x2='{x}' y2='{H - 38}' stroke='{GRID}'/>")
        b.append(text(x, H - 20, f"{v:.2f}", 11, MUTED, "middle"))
    x8 = left + 0.8 * scale
    b.append(f"<line x1='{x8}' y1='{top - 14}' x2='{x8}' y2='{H - 38}' stroke='{INK}' stroke-width='2' "
             f"stroke-dasharray='5 4'/>")
    b.append(text(x8, top - 18, "required: 0.8", 12, INK, "middle", "bold"))
    for i, (label, v, c) in enumerate(rows):
        y = top + i * (bar + 14)
        b.append(text(left - 12, y + bar / 2 + 5, label, 13, INK, "end"))
        b.append(f"<rect x='{left}' y='{y}' width='{v * scale:.1f}' height='{bar}' rx='4' fill='{c}'/>")
        b.append(text(left + v * scale + 8, y + bar / 2 + 5, f"{v:.2f}", 13, c, weight="bold"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- predictors, three tests
def predictors():
    s = ANALYSIS["spearman_with_spider_dy2"]
    rows = [("Fingerprint (M3)", 0.891, 0.300, s["M3_combined"]),
            ("Configuration, learned weights (B2)", 0.771, 0.310, s["B2c_learned"]),
            ("Count differing settings (B1)", 0.435, 0.239, s["B1_hamming"]),
            ("Text similarity of the configs (B3)", 0.050, 0.110, s["B3_textual"])]
    tests = [("Final test (12 templates)", ORANGE), ("Replication (12 new templates)", GREY),
             ("Spider (400 real-world questions)", BLUE)]
    W, left, top, bar, gap, scale = 820, 300, 96, 14, 24, 460
    H = top + len(rows) * (3 * bar + gap) + 40
    b = [text(24, 34, "How well does each predictor rank the 28 harness pairs?", 17, weight="bold"),
         text(24, 56, "Spearman correlation with how differently the pairs actually succeeded (1 = perfect order)",
              12, MUTED)]
    lx = 24
    for name, c in tests:
        b.append(f"<rect x='{lx}' y='68' width='12' height='12' rx='2' fill='{c}'/>")
        b.append(text(lx + 18, 79, name, 12))
        lx += 18 + 7.2 * len(name) + 24
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        x = left + v * scale
        b.append(f"<line x1='{x}' y1='{top - 4}' x2='{x}' y2='{H - 34}' stroke='{GRID}'/>")
        b.append(text(x, H - 18, f"{v:.2f}", 11, MUTED, "middle"))
    for i, (label, *vals) in enumerate(rows):
        y = top + i * (3 * bar + gap)
        b.append(text(left - 12, y + 1.5 * bar + 4, label, 13, INK, "end", "bold" if i == 0 else "normal"))
        for j, (v, (_, c)) in enumerate(zip(vals, tests)):
            yy = y + j * bar
            b.append(f"<rect x='{left}' y='{yy}' width='{max(v, 0) * scale:.1f}' height='{bar - 3}' rx='3' fill='{c}'/>")
            b.append(text(left + max(v, 0) * scale + 6, yy + bar - 4, f"{v:+.2f}", 11, c, weight="bold"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- scatter: fingerprint vs configuration
def scatter():
    pairs = ANALYSIS["pairs"]
    y = ANALYSIS["spider_dy2_split_half"]
    cross = [a[1] != b[1] for a, b in pairs]
    s = ANALYSIS["spearman_with_spider_dy2"]
    panels = [("The fingerprint (M3)", ANALYSIS["distances"]["M3_combined"], s["M3_combined"]),
              ("The configuration (B2, learned weights)", ANALYSIS["distances"]["B2c_learned"], s["B2c_learned"])]
    W, H, pw, ph, top = 1000, 470, 400, 300, 96
    ylo, yhi = min(y) - 0.002, max(y) + 0.002
    b = [text(24, 34, "Predicted distance against actual outcome distance, one dot per harness pair", 17,
              weight="bold"),
         text(24, 56, "Dashed line = trend. Upward-sloping cloud = good prediction. Purple: the pair differs in "
              "memory; grey: same memory.", 12, MUTED)]
    for p, (title, x, rho) in enumerate(panels):
        x0 = 80 + p * (pw + 90)
        xlo, xhi = min(x) * 0.9, max(x) * 1.05
        X = lambda v: x0 + (v - xlo) / (xhi - xlo) * pw  # noqa: E731,B023
        Y = lambda v: top + ph - (v - ylo) / (yhi - ylo) * ph  # noqa: E731
        b.append(f"<rect x='{x0}' y='{top}' width='{pw}' height='{ph}' fill='none' stroke='{GRID}'/>")
        b.append(text(x0, top - 12, title, 14, INK, weight="bold"))
        b.append(text(x0 + pw, top - 12, f"Spearman {rho:+.2f}", 13, BLUE, "end", "bold"))
        b.append(text(x0 + pw / 2, top + ph + 24, "predicted distance →", 12, MUTED, "middle"))
        if p == 0:
            b.append(f"<text x='{x0 - 18}' y='{top + ph / 2}' font-size='12' fill='{MUTED}' text-anchor='middle' "
                     f"transform='rotate(-90 {x0 - 18} {top + ph / 2})'>actual outcome distance →</text>")
        n = len(x)
        mx, my = sum(x) / n, sum(y) / n
        slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
        x1, x2 = min(x), max(x)
        b.append(f"<line x1='{X(x1):.1f}' y1='{Y(my + slope * (x1 - mx)):.1f}' x2='{X(x2):.1f}' "
                 f"y2='{Y(my + slope * (x2 - mx)):.1f}' stroke='{BLUE}' stroke-width='2' stroke-dasharray='6 4'/>")
        for xi, yi, c in zip(x, y, cross):
            col = PURPLE if c else GREY
            b.append(f"<circle cx='{X(xi):.1f}' cy='{Y(yi):.1f}' r='6' fill='{col}' fill-opacity='0.8' "
                     f"stroke='#ffffff'/>")
    b.append(text(24, H - 20, "The configuration gives only 7 different predictions (columns of dots): it knows "
             "which settings differ, not how the harnesses behave.", 12, MUTED))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- contrasts with uncertainty
def contrasts():
    c = ANALYSIS["contrasts"]
    m3 = ANALYSIS["m3_alone"]
    rows = [("Does the fingerprint predict at all?", "M3 alone", m3["rho"], m3["ci95"], GREEN),
            ("Better than the configuration? (main question)", "M3 − B2", c["PRIMARY_M3_minus_B2c"]["diff"],
             c["PRIMARY_M3_minus_B2c"]["ci95"], BLUE),
            ("Better than running 24 other templates?", "M3 − B4", c["M3_minus_B4c"]["diff"],
             c["M3_minus_B4c"]["ci95"], BLUE),
            ("Better than counting differing settings?", "M3 − B1", c["M3_minus_B1"]["diff"],
             c["M3_minus_B1"]["ci95"], BLUE),
            ("Sharper probes (bank v2) better?", "M3v2 − M3", c["M3v2_minus_M3"]["diff"],
             c["M3v2_minus_M3"]["ci95"], ORANGE)]
    W, left, right, top, step = 960, 360, 740, 90, 46
    H = top + len(rows) * step + 40
    lo, hi = -0.4, 1.0
    X = lambda v: left + (v - lo) / (hi - lo) * (right - left)  # noqa: E731
    b = [text(24, 34, "The answers, with their uncertainty", 17, weight="bold"),
         text(right + 24, top - 24, "value  [95 % range]", 11, MUTED),
         text(24, 56, "Dot = measured value; bar = 95 % range from resampling the databases. "
              "A bar that crosses 0 means: not established.", 12, MUTED)]
    for v in (-0.25, 0, 0.25, 0.5, 0.75, 1.0):
        b.append(f"<line x1='{X(v)}' y1='{top - 10}' x2='{X(v)}' y2='{H - 36}' "
                 f"stroke='{INK if v == 0 else GRID}' stroke-width='{2 if v == 0 else 1}'/>")
        b.append(text(X(v), H - 18, f"{v:+.2f}" if v else "0", 11, MUTED, "middle"))
    for i, (q, lab, v, (a, z), col) in enumerate(rows):
        y = top + i * step
        b.append(text(left - 14, y + 2, q, 13, INK, "end", "bold" if i == 1 else "normal"))
        b.append(text(left - 14, y + 18, lab, 11, MUTED, "end"))
        b.append(f"<line x1='{X(a):.1f}' y1='{y + 6}' x2='{X(z):.1f}' y2='{y + 6}' stroke='{col}' "
                 f"stroke-width='5' stroke-linecap='round' stroke-opacity='0.45'/>")
        b.append(f"<circle cx='{X(v):.1f}' cy='{y + 6}' r='7' fill='{col}'/>")
        b.append(text(right + 24, y + 11, f"{v:+.2f}  [{a:+.2f}, {z:+.2f}]", 12, col, weight="bold"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- success per harness
def success():
    rates = ANALYSIS["success_rate_per_harness"]
    W, H, left, bottom, top, bw = 820, 360, 70, 290, 80, 62
    Y = lambda v: bottom - v * (bottom - top) / 0.8  # noqa: E731
    b = [text(24, 34, "How often each harness solved the 400 Spider questions", 17, weight="bold"),
         text(24, 56, "Harness name = memory, instructions, reminder (1 = on). Full memory helps; "
              "the other two settings barely matter here.", 12, MUTED)]
    for v in (0, 0.2, 0.4, 0.6, 0.8):
        b.append(f"<line x1='{left}' y1='{Y(v)}' x2='{W - 30}' y2='{Y(v)}' stroke='{GRID}'/>")
        b.append(text(left - 8, Y(v) + 4, f"{v:.0%}", 11, MUTED, "end"))
    for i, (h, v) in enumerate(rates.items()):
        x = left + 20 + i * (bw + 24) + (24 if i >= 4 else 0)
        col = BLUE if h[1] == "1" else GREY
        b.append(f"<rect x='{x}' y='{Y(v):.1f}' width='{bw}' height='{bottom - Y(v):.1f}' rx='4' fill='{col}'/>")
        b.append(text(x + bw / 2, Y(v) - 6, f"{v:.0%}", 12, col, "middle", "bold"))
        b.append(text(x + bw / 2, bottom + 18, h, 12, INK, "middle"))
    b.append(text(left + 20 + 2 * (bw + 24) - 12, bottom + 44, "short memory", 12, MUTED, "middle", "bold"))
    b.append(text(left + 44 + 6 * (bw + 24) - 12, bottom + 44, "full memory", 12, BLUE, "middle", "bold"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- three maps: settings, behavior, outcome
def _mds(d, names):
    """Classical multidimensional scaling: 2-D positions whose distances match d as well as possible."""
    import numpy as np
    n = len(names)
    m = np.zeros((n, n))
    for (a, b_), v in zip(ANALYSIS["pairs"], d):
        i, j = names.index(a), names.index(b_)
        m[i, j] = m[j, i] = v
    j_ = np.eye(n) - 1 / n
    bm = -0.5 * j_ @ (m ** 2) @ j_
    w, v = np.linalg.eigh(bm)
    idx = np.argsort(w)[::-1][:2]
    return v[:, idx] * np.sqrt(np.maximum(w[idx], 0)), w


def _align(x, ref):
    """Rotate/reflect and scale x onto ref (Procrustes), so the three maps can be compared by eye."""
    import numpy as np
    xc, rc = x - x.mean(0), ref - ref.mean(0)
    u, s_, vt = np.linalg.svd(xc.T @ rc)
    r = u @ vt
    scale = s_.sum() / (xc ** 2).sum()
    return scale * xc @ r


def maps():
    import numpy as np
    names = ANALYSIS["harnesses"]
    out, _ = _mds(ANALYSIS["spider_dy_plugin"], names)
    out = out - out.mean(0)
    panels = [("1. Settings", "the configuration (B2, learned weights)",
               _align(_mds(ANALYSIS["distances"]["B2c_learned"], names)[0], out)),
              ("2. Behavior", "the fingerprint (24 probes, our own databases)",
               _align(_mds(ANALYSIS["distances"]["M3_combined"], names)[0], out)),
              ("3. Outcome", "success on 400 Spider questions", out)]
    allp = np.vstack([p_[2] for p_ in panels])
    lim = np.abs(allp).max() * 1.25
    W, H, pw, top = 1000, 470, 290, 110
    b = [text(24, 34, "Three maps of the same eight harnesses", 17, weight="bold"),
         text(24, 56, "Close together = similar. Each map is drawn from that panel's distances only "
              "(multidimensional scaling), then turned to face the same way as the outcome map.", 12, MUTED),
         text(24, 74, "The question of the study: which of maps 1 and 2 looks more like map 3?", 12, INK, weight="bold")]
    for k, (title, sub, pos) in enumerate(panels):
        x0 = 30 + k * (pw + 25)
        cx, cy = x0 + pw / 2, top + pw / 2
        b.append(f"<rect x='{x0}' y='{top}' width='{pw}' height='{pw}' rx='10' fill='#f9fafb' stroke='{GRID}'/>")
        b.append(text(x0 + 10, top + 22, title, 14, INK, weight="bold"))
        b.append(text(x0 + 10, top + 40, sub, 11, MUTED))
        pts = [(cx + px / lim * pw / 2, cy - py / lim * pw / 2 + 12, nm) for (px, py), nm in zip(pos, names)]
        for sx, sy, nm in pts:
            col = BLUE if nm[1] == "1" else GREY
            b.append(f"<circle cx='{sx:.1f}' cy='{sy:.1f}' r='7' fill='{col}' stroke='#ffffff'/>")
        clusters = []                    # nearby harnesses share one label
        for sx, sy, nm in sorted(pts, key=lambda t: t[1]):
            for c_ in clusters:
                if any(abs(sx - a) < 45 and abs(sy - b_) < 20 for a, b_, _ in c_):
                    c_.append((sx, sy, nm))
                    break
            else:
                clusters.append([(sx, sy, nm)])
        for c_ in clusters:
            xs, ys = [t[0] for t in c_], [t[1] for t in c_]
            same = max(xs) - min(xs) < 4 and max(ys) - min(ys) < 4
            label = (" = " if same else ", ").join(sorted(t[2] for t in c_))
            right_side = sum(xs) / len(xs) > cx
            lx = (min(xs) - 12) if right_side else (max(xs) + 12)
            b.append(text(lx, sum(ys) / len(ys) + 4, label, 11, INK, "end" if right_side else "start"))
    b.append(f"<circle cx='34' cy='{top + pw + 30}' r='6' fill='{BLUE}'/>")
    b.append(text(46, top + pw + 34, "full memory", 12))
    b.append(f"<circle cx='146' cy='{top + pw + 30}' r='6' fill='{GREY}'/>")
    b.append(text(158, top + pw + 34, "short memory", 12))
    b.append(text(24, H - 20, "Map 1 knows only the three switches (in two dimensions the weakest one drops out, so pairs "
             "coincide). Map 2 places each harness by how it actually behaves.", 12, MUTED))
    return svg(W, H, "".join(b))


if __name__ == "__main__":
    for name, fn in (("spider_yardstick", yardstick), ("spider_predictors", predictors), ("spider_scatter", scatter),
                     ("spider_contrasts", contrasts), ("spider_success", success),
                     ("spider_maps", maps)):
        (HERE / f"{name}.svg").write_text(fn())
        print(f"wrote figures/{name}.svg")
