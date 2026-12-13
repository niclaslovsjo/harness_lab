"""Run the study panel on the frozen Spider task selection (iteration 07).

    uv run python studies/01_geometry/run_spider.py --split pilot --name spider_pilot
    uv run python studies/01_geometry/run_spider.py --split main --name spider_main
    uv run python studies/01_geometry/run_spider.py --resume results/spider_main/<timestamp>
    uv run python studies/01_geometry/run_spider.py --panel v3 --split main --k 10 --name spider_v3_main

Tasks come from spider_tasks.json, in its round-robin order over databases; for
each task all harnesses run before the next task starts, so a run stopped early
still has balanced data. Every episode is appended to episodes.jsonl at once.
--resume continues a stopped run (same code version required) and skips the
(task, harness) pairs that are already done.

An exception inside one episode is recorded as a failed episode with
failure_type "error" and the run continues; three errors in a row stop the run.
The main split requires the panel's freeze file (v2: FROZEN_SPIDER.md, iteration 07;
v3: FROZEN_PANEL_V3.md, iteration 08) and a clean working tree. --k runs the
first k questions of every database of the frozen main selection.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from harness_lab.evaluation import run_episode
from harness_lab.harness import load_harnesses
from harness_lab.model import LocalModel, ModelConfig
from harness_lab.provenance import code_version
from harness_lab.spider import SPIDER_ROOT, make_spider_task

sys.path.insert(0, str(Path(__file__).parent))
from run_episodes import failure_type, summarize  # noqa: E402

HERE = Path(__file__).parent
SELECTION = HERE / "spider_tasks.json"
PANELS = {"v2": ("configs/harnesses", "FROZEN_SPIDER.md"),          # iteration 07
          "v3": ("configs/harnesses_v3", "FROZEN_PANEL_V3.md")}     # iteration 08
EPISODE_SEED = 0          # one episode per (task, harness); same sampling seed as earlier runs (rep 0)
MAX_CONSECUTIVE_ERRORS = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["pilot", "main"])
    ap.add_argument("--name")
    ap.add_argument("--resume", type=Path, help="results directory of a stopped run")
    ap.add_argument("--limit", type=int, help="run only the first N tasks (smoke test; pilot split only)")
    ap.add_argument("--harnesses", nargs="+", default=["all"])
    ap.add_argument("--panel", choices=sorted(PANELS), default="v2")
    ap.add_argument("--k", type=int, help="first k questions of every database (main split)")
    args = ap.parse_args()

    cv = code_version()
    if args.resume:
        out = (args.resume if args.resume.is_absolute() else HERE.parent.parent / args.resume)
        cfg = json.loads((out / "config.json").read_text())
        if cv != cfg["code"]:
            sys.exit(f"code version differs from the stopped run: {cv} vs {cfg['code']}")
        split, limit, hnames = cfg["split"], cfg["limit"], cfg["harness_names"]
        panel, k = cfg.get("panel", "v2"), cfg.get("k")
    else:
        if not (args.split and args.name):
            sys.exit("--split and --name are required (or --resume)")
        split, limit, hnames = args.split, args.limit, args.harnesses
        panel, k = args.panel, args.k
        if split == "main":
            if not (HERE / PANELS[panel][1]).exists():
                sys.exit(f"The Spider main split is locked for panel {panel}: no {PANELS[panel][1]}.")
            if limit is not None or hnames != ["all"]:
                sys.exit("The main split always runs every task with every harness.")
        if cv.get("dirty", True) and split == "main":
            sys.exit("The main split requires a clean working tree.")

    sel = json.loads(SELECTION.read_text())[split]
    indices = sel["indices"]
    if k is not None:              # selection is in round-robin order: slot 0 of every database, slot 1, ...
        if not 1 <= k <= sel["k"]:
            sys.exit(f"--k must be between 1 and {sel['k']}")
        indices = indices[: k * len(indices) // sel["k"]]
    indices = indices[:limit] if limit else indices
    harnesses = load_harnesses(HERE / PANELS[panel][0], None if hnames == ["all"] else hnames)
    mcfg = ModelConfig.from_json(HERE / "configs" / "model.json")

    if not args.resume:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = HERE / "results" / args.name / stamp
        out.mkdir(parents=True)
        (out / "config.json").write_text(json.dumps(
            {"model": mcfg.__dict__, "harnesses": [h.provenance() for h in harnesses],
             "harness_names": hnames, "code": cv, "split": split, "limit": limit, "panel": panel, "k": k,
             "spider_question_file": sel["question_file"], "spider_zip_sha256": sel["zip_sha256"],
             "n_tasks": len(indices), "episode_seed": EPISODE_SEED, "argv": sys.argv}, indent=2))
    log = out / "episodes.jsonl"
    done = set()
    if log.exists():
        lines = log.read_text().splitlines()
        if lines:
            try:
                json.loads(lines[-1])
            except json.JSONDecodeError:   # killed while writing: drop the partial last line
                lines = lines[:-1]
                log.write_text("".join(line + "\n" for line in lines))
        for line in lines:
            e = json.loads(line)
            done.add((e["task_id"], e["harness"]))
    with open(out / "resumes.log", "a") as rl:
        rl.write(f"{datetime.now(timezone.utc).isoformat()} start, {len(done)} episodes already done\n")

    if not (SPIDER_ROOT / sel["question_file"]).exists():
        sys.exit("Spider is not downloaded (studies/01_geometry/fetch_spider.sh).")
    model = LocalModel(mcfg)
    total, n_new, errors_in_row, t_start = len(indices) * len(harnesses), 0, 0, time.monotonic()
    with open(log, "a") as f:
        for idx in indices:
            task = make_spider_task(split, idx)
            for h in harnesses:
                if (task.task_id, h.name) in done:
                    continue
                try:
                    ep = run_episode(model, h, task, seed=EPISODE_SEED)
                    ep["failure_type"] = failure_type(ep)
                    errors_in_row = 0
                except Exception:  # noqa: BLE001 - recorded, see module docstring
                    ep = {"task_id": task.task_id, "harness": h.name, "harness_sha256": h.sha256,
                          "seed": EPISODE_SEED, "success": False, "submitted": False, "n_steps": 0,
                          "budget_exhausted": False, "wall_s": 0.0, "usage": {}, "steps": [],
                          "failure_type": "error", "error": traceback.format_exc()}
                    errors_in_row += 1
                f.write(json.dumps(ep) + "\n")
                f.flush()
                done.add((task.task_id, h.name))
                n_new += 1
                rate = (time.monotonic() - t_start) / n_new
                print(f"[{len(done)}/{total}] {h.name} {task.task_id} -> {ep['failure_type']} "
                      f"({ep['n_steps']} steps, {ep['wall_s']:.0f}s; eta {(total - len(done)) * rate / 3600:.1f} h; "
                      f"MLX cache {model.memory_stats()['cache'] / 1e9:.2f} GB)",
                      flush=True)
                if errors_in_row >= MAX_CONSECUTIVE_ERRORS:
                    sys.exit(f"{MAX_CONSECUTIVE_ERRORS} errors in a row; stopped. Fix, then --resume {out}")

    episodes = [json.loads(line) for line in log.read_text().splitlines()]
    summary = summarize(episodes, {h.name: h.factors["memory"] for h in harnesses})
    n_err = sum(e["failure_type"] == "error" for e in episodes)
    summary += f"\nerrors: {n_err}"
    (out / "summary.txt").write_text(summary + "\n")
    print("\n" + summary)
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
