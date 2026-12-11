#!/usr/bin/env bash
# Iteration 07 main run (protocol P13). Requires FROZEN_SPIDER.md and a clean tree.
# Keeps the Mac awake. To continue a stopped run:
#   caffeinate -i uv run python studies/01_geometry/run_spider.py --resume studies/01_geometry/results/spider_main/<timestamp>
set -euo pipefail
cd "$(dirname "$0")/../.."
caffeinate -i uv run python studies/01_geometry/run_spider.py --split main --name spider_main
