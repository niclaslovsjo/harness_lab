"""First milestone (README): one task, two harnesses, one replayed history,
two action distributions, the same three SQL candidates scored under each,
and one full episode per harness.

    uv run python studies/01_geometry/milestone.py [--harnesses H000 H111] [--episodes 1]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from harness_lab.environment import TOOLS, Environment, make_task
from harness_lab.evaluation import run_episode
from harness_lab.harness import load_harnesses
from harness_lab.model import LocalModel, ModelConfig
from harness_lab.probes import Probe, fingerprint, hellinger_distance, measure
from harness_lab.provenance import code_version

HERE = Path(__file__).parent

# Development task (not part of any evaluation split).
TASK_TEMPLATE, TASK_SEED = "revenue_per_customer", 1000

CANDIDATES = [
    "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id",    # correct
    "SELECT customer_id, SUM(revenue) FROM orders GROUP BY customer_id",   # repeats the error
    "SELECT customer_id, COUNT(amount) FROM orders GROUP BY customer_id",  # valid but wrong
]


def build_probe() -> Probe:
    """Record a raw history by executing real tool calls in the environment."""
    task = make_task(TASK_TEMPLATE, TASK_SEED)
    env = Environment(task)
    env.step("list_tables")
    env.step("inspect_schema", "orders")
    env.step("execute_sql", CANDIDATES[1])
    return Probe("error_recovery/unknown_column/0", task.question, list(env.events),
                 CANDIDATES, kind="error_recovery")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harnesses", nargs="+", default=["H000", "H111"])
    ap.add_argument("--episodes", type=int, default=1, help="full episodes per harness")
    args = ap.parse_args()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / "milestone" / stamp
    out.mkdir(parents=True)

    mcfg = ModelConfig.from_json(HERE / "configs" / "model.json")
    model = LocalModel(mcfg)
    harnesses = load_harnesses(HERE / "configs" / "harnesses_v1", args.harnesses)
    probe = build_probe()
    (out / "probe.json").write_text(json.dumps(probe.to_dict(), indent=2))
    (out / "config.json").write_text(json.dumps(
        {"model": mcfg.__dict__, "harnesses": [h.provenance() for h in harnesses],
         "code": code_version(), "task": [TASK_TEMPLATE, TASK_SEED],
         "argv": sys.argv}, indent=2))

    # --- Probe measurements -------------------------------------------------------
    print(f"Probe: {probe.probe_id}")
    for e in probe.history:
        print(f"  {e.tool}({e.arg or ''}) -> {e.observation.splitlines()[0]}")
    records = []
    with open(out / "probe_measurements.jsonl", "w") as f:
        for h in harnesses:
            rec = measure(model, h, probe)
            records.append(rec)
            f.write(json.dumps(rec) + "\n")

    print(f"\nTool choice (action temperature {mcfg.action_temperature}):")
    print(f"  {'':16}" + "".join(f"{h.name:>10}" for h in harnesses))
    for k, t in enumerate(TOOLS):
        print(f"  {t:16}" + "".join(f"{r['tool']['probs'][k]:>10.1%}" for r in records))
    print(f"  {'(action mass)':16}" + "".join(f"{r['tool']['action_mass']:>10.1%}" for r in records))
    print(f"  {'(prompt tokens)':16}" + "".join(f"{r['tool']['prompt_tokens']:>10}" for r in records))

    print("\nSQL candidates, conditional on execute_sql (normalized over the 3 candidates):")
    for c, sql in enumerate(CANDIDATES):
        print(f"  [{c + 1}] {sql}")
        print("      " + "".join(
            f"{r['harness']}: p={r['args']['probs'][c]:.3f} logp={r['args']['scores'][c]['logprob']:.1f}   "
            for r in records))

    if len(records) >= 2:
        a, b = records[0], records[1]
        d_tool = hellinger_distance(fingerprint([a["tool"]["probs"]]), fingerprint([b["tool"]["probs"]]))
        d_arg = hellinger_distance(fingerprint([a["args"]["probs"]]), fingerprint([b["args"]["probs"]]))
        print(f"\nDistances {a['harness']} vs {b['harness']} (one probe; illustration only):")
        print(f"  d_tool={d_tool:.3f}  d_arg={d_arg:.3f}  d_combined={np.sqrt(0.5*d_tool**2 + 0.5*d_arg**2):.3f}")

    # --- Full episodes ----------------------------------------------------------------
    print(f"\nFull episodes on {TASK_TEMPLATE}-{TASK_SEED}:")
    task = make_task(TASK_TEMPLATE, TASK_SEED)
    with open(out / "episodes.jsonl", "w") as f:
        for h in harnesses:
            for rep in range(args.episodes):
                ep = run_episode(model, h, task, seed=rep)
                f.write(json.dumps(ep) + "\n")
                trace = " -> ".join(
                    s["tool"] + ("" if s["event"]["ok"] else "(ERR)") for s in ep["steps"])
                print(f"  {h.name} seed={rep}: success={ep['success']} steps={ep['n_steps']} "
                      f"{ep['wall_s']:.1f}s  {trace}")
                for s in ep["steps"]:
                    if s["event"]["arg"]:
                        print(f"      {s['tool']}: {s['event']['arg']}")

    (out / "usage.json").write_text(json.dumps(model.usage.as_dict(), indent=2))
    print(f"\nTotal usage: {model.usage.as_dict()}")
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
