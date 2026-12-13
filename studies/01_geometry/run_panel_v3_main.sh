#!/usr/bin/env bash
# Iteration 08 main run (protocol P14). Requires FROZEN_PANEL_V3.md and a clean tree.
# Keeps the Mac awake. To continue a stopped run:
#   caffeinate -i uv run python studies/01_geometry/run_spider.py --resume studies/01_geometry/results/spider_v3_main/<timestamp>
set -euo pipefail
cd "$(dirname "$0")/../.."
caffeinate -i uv run python studies/01_geometry/run_spider.py --panel v3 --split main --k 8 --name spider_v3_main
