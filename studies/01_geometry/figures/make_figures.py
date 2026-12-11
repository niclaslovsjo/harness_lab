"""Draw the figures of explainer.md as plain SVG (no plotting library needed).

    uv run python studies/01_geometry/figures/make_figures.py

All numbers are copied from documented results:
final_test.md, iterations/06_replication.md and progress_report.md (section 10).
Every figure has its own white card background so it reads in light and dark mode.
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).parent
FONT = "font-family='-apple-system, Segoe UI, Helvetica, Arial, sans-serif'"
INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE, GREEN = "#2563eb", "#ea580c", "#16a34a"


def svg(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' {FONT}>"
            f"<rect x='0' y='0' width='{w}' height='{h}' rx='14' fill='#ffffff' stroke='{GRID}'/>"
            f"{body}</svg>\n")


def text(x, y, s, size=13, color=INK, anchor="start", weight="normal"):
    return (f"<text x='{x}' y='{y}' font-size='{size}' fill='{color}' "
            f"text-anchor='{anchor}' font-weight='{weight}'>{s}</text>")


# ---------------------------------------------------------------- figure 1
def predictors():
    rows = [  # label, cost note, final test, replication
        ("Fingerprint (M3)", "18 min of probes", 0.891, 0.300),
        ("Configuration, learned weights (B2)", "free", 0.771, 0.310),
        ("Count differing settings (B1)", "free", 0.435, 0.239),
        ("Run the harnesses on other tasks (B4)", "42 min of runs (172 min in the replication)", 0.241, 0.230),
        ("Text similarity of the configs (B3)", "free", 0.050, 0.110),
    ]
    W, left, top, bar, gap, scale = 820, 300, 92, 16, 22, 460
    H = top + len(rows) * (2 * bar + gap) + 40
    b = [text(24, 34, "How well does each predictor rank the 28 harness pairs?", 17, weight="bold"),
         text(24, 56, "Spearman correlation with how differently the pairs actually succeeded (1 = perfect order, 0 = none)",
              12, MUTED),
         f"<rect x='{left}' y='66' width='12' height='12' rx='2' fill='{BLUE}'/>",
         text(left + 18, 77, "Final test (12 templates)", 12),
         f"<rect x='{left + 190}' y='66' width='12' height='12' rx='2' fill='{ORANGE}'/>",
         text(left + 208, 77, "Replication (12 new templates)", 12)]
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        x = left + v * scale
        b.append(f"<line x1='{x}' y1='{top - 4}' x2='{x}' y2='{H - 34}' stroke='{GRID}'/>")
        b.append(text(x, H - 18, f"{v:.2f}", 11, MUTED, "middle"))
    for i, (label, cost, ft, rp) in enumerate(rows):
        y = top + i * (2 * bar + gap)
        bold = "bold" if i == 0 else "normal"
        b.append(text(left - 12, y + bar - 2, label, 13, INK, "end", bold))
        b.append(text(left - 12, y + 2 * bar + 1, cost, 11, MUTED, "end"))
        for j, (v, c) in enumerate(((ft, BLUE), (rp, ORANGE))):
            yy = y + j * bar
            b.append(f"<rect x='{left}' y='{yy}' width='{v * scale:.1f}' height='{bar - 3}' rx='3' fill='{c}'/>")
            b.append(text(left + v * scale + 6, yy + bar - 5, f"{v:+.2f}", 11, c, weight="bold"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- figure 2
FINAL = {
    "amount_in_month": [4, 4, 4, 4, 4, 4, 4, 4],
    "average_salary_by_department": [0, 0, 0, 0, 4, 4, 4, 4],
    "books_per_genre": [4, 4, 0, 0, 4, 4, 4, 4],
    "direct_reports": [0, 0, 0, 4, 0, 0, 0, 0],
    "distinct_products_per_customer": [0, 0, 0, 0, 1, 0, 4, 0],
    "employees_in_department": [0, 1, 0, 3, 1, 1, 1, 1],
    "large_orders": [4, 4, 4, 4, 4, 4, 4, 4],
    "most_expensive_per_category": [0, 0, 0, 0, 1, 0, 2, 0],
    "readers_without_loans": [0, 0, 0, 0, 4, 4, 4, 4],
    "sales_share_by_category": [0, 0, 0, 0, 0, 0, 0, 0],
    "students_per_course": [0, 0, 0, 4, 4, 4, 4, 4],
    "top_selling_products": [0, 0, 0, 0, 4, 4, 4, 4],
}
REPLICATION = {
    "above_department_average": [2, 2, 2, 2, 2, 4, 2, 4],
    "all_people_names": [4, 4, 0, 4, 4, 4, 4, 4],
    "average_order_total": [0, 4, 0, 0, 3, 0, 0, 0],
    "guest_countries": [4, 4, 4, 4, 4, 4, 4, 4],
    "guests_from_country": [4, 4, 4, 4, 4, 4, 4, 4],
    "highest_room_price": [4, 4, 4, 4, 4, 4, 4, 4],
    "loans_per_member": [0, 4, 0, 4, 4, 4, 4, 4],
    "nights_per_guest": [4, 0, 0, 0, 4, 4, 4, 0],
    "prolific_authors": [4, 4, 0, 4, 4, 4, 4, 4],
    "salary_per_office_city": [0, 0, 0, 0, 0, 0, 0, 0],
    "second_highest_salary": [0, 0, 0, 0, 2, 3, 1, 2],
    "top_student_in_course": [0, 0, 0, 0, 2, 3, 2, 2],
}
SHADES = ["#f3f4f6", "#d1fae5", "#86efac", "#22c55e", "#15803d"]


def heat(x0, y0, title, subtitle, data):
    cell, lab = 30, 200
    b = [text(x0, y0, title, 15, weight="bold"), text(x0, y0 + 18, subtitle, 12, MUTED)]
    y1 = y0 + 66
    harnesses = ["000", "001", "010", "011", "100", "101", "110", "111"]
    for j, h in enumerate(harnesses):
        b.append(text(x0 + lab + j * cell + cell / 2, y1 - 8, h, 11, MUTED, "middle"))
    b.append(f"<line x1='{x0 + lab + 4 * cell}' y1='{y1 - 24}' x2='{x0 + lab + 4 * cell}' "
             f"y2='{y1 + len(data) * cell + 4}' stroke='{INK}' stroke-width='2' stroke-dasharray='4 3'/>")
    b.append(text(x0 + lab + 2 * cell, y1 - 26, "short memory", 11, INK, "middle", "bold"))
    b.append(text(x0 + lab + 6 * cell, y1 - 26, "full memory", 11, INK, "middle", "bold"))
    for i, (name, vals) in enumerate(data.items()):
        y = y1 + i * cell
        b.append(text(x0 + lab - 8, y + cell / 2 + 4, name.replace("_", " "), 11, INK, "end"))
        for j, v in enumerate(vals):
            x = x0 + lab + j * cell
            b.append(f"<rect x='{x + 1}' y='{y + 1}' width='{cell - 2}' height='{cell - 2}' rx='4' fill='{SHADES[v]}'/>")
            b.append(text(x + cell / 2, y + cell / 2 + 4, str(v), 11, "#ffffff" if v >= 3 else INK, "middle"))
    return "".join(b)


def outcomes():
    W, H = 1000, 540
    b = [heat(24, 36, "Final test", "Memory decides almost everything: a clear pattern", FINAL),
         heat(520, 36, "Replication", "New tasks: a patchwork, no single factor decides", REPLICATION),
         text(24, H - 20, "Successes out of 4 attempts. Columns are the 8 harnesses (memory, instructions, "
              "reminder; 1 = on). Most cells are 0 or 4: the agent either always or never solves a task.",
              12, MUTED)]
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------- figure 3
def reliability():
    r12 = 0.53
    r1 = r12 / (12 - 11 * r12)            # Spearman-Brown, solved for one template
    sb = lambda k: k * r1 / (1 + (k - 1) * r1)  # noqa: E731
    W, H, left, right, top, bottom = 820, 420, 70, 790, 80, 360
    X = lambda k: left + (k / 110) * (right - left)  # noqa: E731
    Y = lambda r: bottom - r * (bottom - top)  # noqa: E731
    b = [text(24, 34, "How many task templates does a stable answer need?", 17, weight="bold"),
         text(24, 56, "Agreement between two independent sets of k templates on how different the harness pairs are",
              12, MUTED)]
    for r in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
        b.append(f"<line x1='{left}' y1='{Y(r)}' x2='{right}' y2='{Y(r)}' stroke='{GRID}'/>")
        b.append(text(left - 8, Y(r) + 4, f"{r:.1f}", 11, MUTED, "end"))
    for k in (0, 12, 25, 45, 75, 100):
        b.append(text(X(k), bottom + 18, str(k), 11, MUTED, "middle"))
    b.append(text((left + right) / 2, bottom + 40, "templates per set (k)", 12, MUTED, "middle"))
    pts = " ".join(f"{X(k):.1f},{Y(sb(k)):.1f}" for k in range(1, 111))
    b.append(f"<polyline points='{pts}' fill='none' stroke='{BLUE}' stroke-width='2.5' stroke-dasharray='6 4'/>")
    for k, r in ((2, 0.15), (6, 0.35), (12, 0.53)):
        b.append(f"<circle cx='{X(k)}' cy='{Y(r)}' r='6' fill='{ORANGE}'/>")
    b.append(text(X(12) + 10, Y(0.53) + 18, "measured (k = 2, 6, 12)", 12, ORANGE, weight="bold"))
    b.append(text(X(12) + 10, Y(0.53) + 34, "each of our tests used 12", 12, ORANGE))
    for k, r in ((45, 0.8), (100, 0.9)):
        b.append(f"<line x1='{X(k)}' y1='{Y(r)}' x2='{X(k)}' y2='{bottom}' stroke='{GREEN}' stroke-dasharray='3 3'/>")
        b.append(f"<circle cx='{X(k)}' cy='{Y(r)}' r='6' fill='{GREEN}'/>")
        b.append(text(X(k), Y(r) - 12, f"≈{k} → {r}", 12, GREEN, "middle", "bold"))
    b.append(text(X(70), Y(0.62), "predicted (Spearman–Brown)", 12, BLUE, "middle"))
    return svg(W, H, "".join(b))


if __name__ == "__main__":
    for name, fn in (("predictors", predictors), ("outcomes", outcomes), ("reliability", reliability)):
        (HERE / f"{name}.svg").write_text(fn())
        print(f"wrote figures/{name}.svg")
