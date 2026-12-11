"""Run full episodes for a grid of harnesses x task instances x repetitions.

    uv run python studies/01_geometry/run_episodes.py --name NAME \
        --template revenue_per_customer --task-seeds 1001 1002 --harnesses all --reps 1 \
        [--harness-dir studies/01_geometry/configs/harnesses_dev/03]

Writes results/<NAME>/<timestamp>/{config.json, episodes.jsonl, summary.txt}.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from harness_lab.environment import make_task
from harness_lab.heldout import HELDOUT_TEMPLATES, TEST_SEEDS
from harness_lab.heldout2 import REPLICATION_TEMPLATES
from harness_lab.evaluation import run_episode
from harness_lab.harness import load_harnesses
from harness_lab.model import LocalModel, ModelConfig
from harness_lab.provenance import code_version

HERE = Path(__file__).parent
HARNESS_DIR = HERE / "configs" / "harnesses"
FREEZE_FILE = HERE / "FROZEN.md"
REPLICATION_FREEZE_FILE = HERE / "FROZEN_REPLICATION.md"


def check_test_split_allowed(seeds: list[int]) -> None:
    """The held-out test split may only run after the protocol freeze (P1):
    FROZEN.md must exist and the code version must be a clean commit."""
    if not FREEZE_FILE.exists():
        sys.exit("The test split is locked: the protocol is not frozen (no FROZEN.md).")
    cv = code_version()
    if cv.get("dirty", True):
        sys.exit("The test split requires a clean working tree (src/ and configs/ committed).")
    if not all(s in TEST_SEEDS for s in seeds):
        sys.exit(f"Test seeds must lie in {TEST_SEEDS.start}-{TEST_SEEDS.stop - 1}.")


def failure_type(ep: dict) -> str:
    if ep["success"]:
        return "success"
    if ep["budget_exhausted"]:
        return "budget_exhausted"
    if not ep["submitted"]:
        return "submitted_without_result"
    return "submitted_wrong_table"


def summarize(episodes: list[dict], memory_of: dict[str, int]) -> str:
    lines = []
    by_h = defaultdict(list)
    for ep in episodes:
        by_h[ep["harness"]].append(ep)
    lines.append(f"{'harness':8} {'success':>9}  failure types")
    for h in sorted(by_h):
        eps = by_h[h]
        n_ok = sum(e["success"] for e in eps)
        types = Counter(failure_type(e) for e in eps if not e["success"])
        lines.append(f"{h:8} {n_ok:>4} / {len(eps):<3}  {dict(types)}")
    for m in (0, 1):
        eps = [e for e in episodes if memory_of[e["harness"]] == m]
        if eps:
            types = Counter(failure_type(e) for e in eps)
            lines.append(f"M={m}: {sum(e['success'] for e in eps)} / {len(eps)} successful; {dict(types)}")
    wall = sum(e["wall_s"] for e in episodes)
    lines.append(f"episodes: {len(episodes)}, wall time: {wall / 60:.1f} min")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--template", required=True)
    ap.add_argument("--task-seeds", type=int, nargs="+", required=True)
    ap.add_argument("--harnesses", nargs="+", default=["all"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--split", choices=["dev", "test", "test2"], default="dev",
                    help="dev: development templates (default); test: held-out templates, "
                         "only after the protocol freeze; test2: replication templates, "
                         "only after the replication freeze (FROZEN_REPLICATION.md)")
    ap.add_argument("--harness-dir", type=Path, default=HARNESS_DIR,
                    help="directory of harness YAML files (default: the eight study harnesses)")
    args = ap.parse_args()

    if args.split == "test":
        check_test_split_allowed(args.task_seeds)
        if args.template not in HELDOUT_TEMPLATES:
            sys.exit(f"unknown held-out template {args.template!r}")
        make = HELDOUT_TEMPLATES[args.template]
    elif args.split == "test2":
        if not REPLICATION_FREEZE_FILE.exists():
            sys.exit("The replication split is locked: no FROZEN_REPLICATION.md.")
        check_test_split_allowed(args.task_seeds)
        if args.template not in REPLICATION_TEMPLATES:
            sys.exit(f"unknown replication template {args.template!r}")
        make = REPLICATION_TEMPLATES[args.template]
    else:
        if min(args.task_seeds) < 1000 or max(args.task_seeds) >= 9000:
            sys.exit("Only development task seeds (1000-8999) may be used with --split dev.")
        make = lambda seed: make_task(args.template, seed)  # noqa: E731
    harnesses = load_harnesses(args.harness_dir, None if args.harnesses == ["all"] else args.harnesses)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / args.name / stamp
    out.mkdir(parents=True)
    mcfg = ModelConfig.from_json(HERE / "configs" / "model.json")
    (out / "config.json").write_text(json.dumps(
        {"model": mcfg.__dict__, "harnesses": [h.provenance() for h in harnesses], "code": code_version(),
         "split": args.split, "template": args.template, "task_seeds": args.task_seeds, "reps": args.reps,
         "argv": sys.argv}, indent=2))

    model = LocalModel(mcfg)
    episodes = []
    total = len(harnesses) * len(args.task_seeds) * args.reps
    with open(out / "episodes.jsonl", "w") as f:
        for h in harnesses:
            for ts in args.task_seeds:
                task = make(ts)
                for rep in range(args.reps):
                    ep = run_episode(model, h, task, seed=rep)
                    ep["failure_type"] = failure_type(ep)
                    episodes.append(ep)
                    f.write(json.dumps(ep) + "\n")
                    f.flush()
                    print(f"[{len(episodes)}/{total}] {h.name} task={ts} rep={rep} "
                          f"-> {ep['failure_type']} ({ep['n_steps']} steps, {ep['wall_s']:.0f}s)",
                          flush=True)

    summary = summarize(episodes, {h.name: h.factors["memory"] for h in harnesses})
    (out / "summary.txt").write_text(summary + "\n")
    print("\n" + summary)
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
