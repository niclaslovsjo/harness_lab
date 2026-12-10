"""Probe bank v2: on-policy divergence probes (protocol P11, iteration 05).

Bank v1 (src/harness_lab/probe_bank.py) was written by hand before we knew where
the panel's decisions split, and 14 of its 24 probes do not separate the panel.
Bank v2 is built by a fixed rule from the calibration episodes of the study panel
(iteration 04, development templates only):

  * For each task instance, collect the action sequences of the eight harnesses.
  * A *divergence state* is a history prefix shared by at least two harnesses
    after which they take different next actions.
  * Every divergence state becomes a tool probe (the shared raw history).
  * If two or more distinct SQL queries were executed by harnesses at that
    state, those queries (sorted) become its SQL candidates: an argument probe.

No held-out template and no test outcome is used.

    uv run python studies/01_geometry/bank_v2.py --list           # show the bank
    uv run python studies/01_geometry/bank_v2.py --measure        # fingerprints (model)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from harness_lab.environment import Event, make_task
from harness_lab.probes import Probe

HERE = Path(__file__).parent
CALIBRATION_GLOB = "results/04_check_reminder_*/*/episodes.jsonl"


def _actions(ep: dict) -> list[tuple[str, str | None]]:
    return [(s["event"]["tool"], s["event"]["arg"]) for s in ep["steps"]]


def divergence_states(episodes: list[dict]) -> list[dict]:
    """Deterministic list of divergence states over all task instances."""
    by_task = defaultdict(list)
    for ep in episodes:
        by_task[ep["task_id"]].append(ep)
    states = []
    for task_id in sorted(by_task):
        eps = sorted(by_task[task_id], key=lambda e: e["harness"])
        children = defaultdict(lambda: defaultdict(set))
        witness = {}  # prefix -> (episode, depth) whose steps realise it
        for ep in eps:
            seq = _actions(ep)
            for k in range(len(seq)):
                children[tuple(seq[:k])][seq[k]].add(ep["harness"])
                witness.setdefault(tuple(seq[:k]), (ep, k))
        for prefix in sorted(children, key=lambda p: (len(p), json.dumps(p))):
            ch = children[prefix]
            if len(ch) < 2:
                continue
            ep, k = witness[prefix]
            sqls = sorted({a for t, a in ch if t == "execute_sql"})
            states.append({
                "task_id": task_id,
                "template": task_id.rsplit("-", 1)[0],
                "seed": int(task_id.rsplit("-", 1)[1]),
                "depth": k,
                "history": [s["event"] for s in ep["steps"][:k]],
                "next_actions": {f"{t}: {a}" if a else t: sorted(hs) for (t, a), hs in ch.items()},
                "sql_candidates": sqls if len(sqls) >= 2 else [],
            })
    return states


def load_calibration_episodes() -> list[dict]:
    files = sorted(HERE.glob(CALIBRATION_GLOB))
    if not files:
        raise FileNotFoundError("no calibration episodes found")
    return [json.loads(line) for f in files for line in open(f)]


def bank_v2() -> list[Probe]:
    probes = []
    for n, s in enumerate(divergence_states(load_calibration_episodes()), start=1):
        task = make_task(s["template"], s["seed"])
        probes.append(Probe(f"V{n:02d}", task.question, [Event.from_dict(e) for e in s["history"]],
                            list(s["sql_candidates"]), kind="divergence"))
    return probes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--name", default="fingerprints_v2")
    args = ap.parse_args()
    if args.list:
        for s, p in zip(divergence_states(load_calibration_episodes()), bank_v2()):
            print(p.probe_id, s["task_id"], "depth", s["depth"], "args", len(p.sql_candidates),
                  json.dumps(s["next_actions"])[:160])
    if not args.measure:
        return

    from harness_lab.harness import load_harnesses
    from harness_lab.model import LocalModel, ModelConfig
    from harness_lab.probes import measure
    from harness_lab.provenance import code_version

    harnesses = load_harnesses(HERE / "configs" / "harnesses")
    bank = bank_v2()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = HERE / "results" / args.name / stamp
    out.mkdir(parents=True)
    mcfg = ModelConfig.from_json(HERE / "configs" / "model.json")
    (out / "config.json").write_text(json.dumps(
        {"model": mcfg.__dict__, "harnesses": [h.provenance() for h in harnesses],
         "code": code_version(), "argv": sys.argv}, indent=2))
    (out / "probe_bank.json").write_text(json.dumps([p.to_dict() for p in bank], indent=1))
    model = LocalModel(mcfg)
    t0 = time.monotonic()
    usage0 = model.usage.as_dict()
    with open(out / "measurements.jsonl", "w") as f:
        for h in harnesses:
            for p in bank:
                rec = measure(model, h, p)
                rec.pop("prompt")
                f.write(json.dumps(rec) + "\n")
            print(f"{h.name}: {len(bank)} probes", flush=True)
    usage1 = model.usage.as_dict()
    (out / "usage.json").write_text(json.dumps(
        {"wall_s": time.monotonic() - t0, **{k: usage1[k] - usage0[k] for k in usage1}}, indent=2))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
