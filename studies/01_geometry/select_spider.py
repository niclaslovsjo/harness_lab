"""Write the frozen Spider task selection to spider_tasks.json (iteration 07).

    uv run python studies/01_geometry/select_spider.py --split pilot --k 2 --n-dbs 12
    uv run python studies/01_geometry/select_spider.py --split main --k K

Uses only the gold queries and the databases (no harness, no model): the
eligibility rules and the seeded draw are in src/harness_lab/spider.py.
Only question indices are stored; Spider itself is not redistributed.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from harness_lab import spider as s

HERE = Path(__file__).parent
OUT = HERE / "spider_tasks.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=list(s.SPLITS), required=True)
    ap.add_argument("--k", type=int, required=True, help="questions per database (even)")
    ap.add_argument("--n-dbs", type=int, help="number of databases (default: all with >= k eligible)")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    if args.k < 2 or args.k % 2:
        ap.error("k must be even and >= 2 (split-half d_Y^2)")

    elig, reasons = s.eligible(args.split)
    indices = s.select(args.split, args.k, args.n_dbs, args.seed)
    qs = s.questions(args.split)
    sel = json.loads(OUT.read_text()) if OUT.exists() else {}
    sel[args.split] = {
        "question_file": s.SPLITS[args.split][0], "zip_sha256": s.SPIDER_ZIP_SHA256,
        "k": args.k, "n_dbs": args.n_dbs, "seed": args.seed,
        "eligibility": dict(sorted(reasons.items())),
        "databases": dict(sorted(Counter(qs[i]["db_id"] for i in indices).items())),
        "indices": indices,
    }
    OUT.write_text(json.dumps(sel, indent=1) + "\n")
    print(f"{args.split}: {len(indices)} tasks over {len(sel[args.split]['databases'])} databases; "
          f"eligibility {reasons}")


if __name__ == "__main__":
    main()
