#!/usr/bin/env bash
# The one-time final test of Study 01 (protocol P9): the eight study harnesses on
# the twelve held-out templates, seeds 9001-9004, one episode each (384 episodes).
# Only runs after the freeze (FROZEN.md) on a clean working tree; see run_episodes.py.
set -euo pipefail
cd "$(dirname "$0")/../.."
for t in large_orders books_per_genre average_salary_by_department amount_in_month \
         distinct_products_per_customer most_expensive_per_category readers_without_loans \
         employees_in_department students_per_course direct_reports sales_share_by_category \
         top_selling_products; do
  uv run python studies/01_geometry/run_episodes.py --split test --name "test_$t" \
      --template "$t" --task-seeds 9001 9002 9003 9004 --harnesses all --reps 1
done
