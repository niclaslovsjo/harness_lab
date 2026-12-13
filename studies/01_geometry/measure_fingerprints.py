"""Measure the behavioral fingerprints of the study panel on the frozen probe bank.

    uv run python studies/01_geometry/measure_fingerprints.py [--name fingerprints]

For every harness and probe: the four tool probabilities, and for the 12
argument probes the teacher-forced log probabilities of the three SQL
candidates. Writes results/<name>/<timestamp>/{config.json, probe_bank.json,
measurements.jsonl}. Uses development templates only (probe_bank.PROBE_SEED).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from harness_lab.harness import load_harnesses
from harness_lab.model import LocalModel, ModelConfig
from harness_lab.probe_bank import probe_bank
from harness_lab.probes import measure
from harness_lab.provenance import code_version

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="fingerprints")
    ap.add_argument("--harness-dir", type=Path, default=HERE / "configs" / "harnesses")
    args = ap.parse_args()
    harnesses = load_harnesses(args.harness_dir)
    bank = probe_bank()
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
                rec.pop("prompt")  # reconstructible from probe_bank.json + harness file
                f.write(json.dumps(rec) + "\n")
            mem = {k: round(v / 1e9, 2) for k, v in model.memory_stats().items()}
            print(f"{h.name}: {len(bank)} probes; MLX GB {mem}", flush=True)
    usage1 = model.usage.as_dict()
    (out / "usage.json").write_text(json.dumps(
        {"wall_s": time.monotonic() - t0, **{k: usage1[k] - usage0[k] for k in usage1}}, indent=2))
    print(f"Saved to {out.relative_to(HERE.parent.parent)}")


if __name__ == "__main__":
    main()
