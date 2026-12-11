#!/usr/bin/env bash
# Iteration 06 (protocol P12): the eight study harnesses on the twelve replication
# templates, seeds 9001-9004, one episode each (384 episodes).
# Only runs with FROZEN_REPLICATION.md on a clean working tree; see run_episodes.py.
set -euo pipefail
cd "$(dirname "$0")/../.."
for t in guests_from_country highest_room_price prolific_authors loans_per_member \
         salary_per_office_city all_people_names second_highest_salary above_department_average \
         guest_countries nights_per_guest average_order_total top_student_in_course; do
  uv run python studies/01_geometry/run_episodes.py --split test2 --name "test2_$t" \
      --template "$t" --task-seeds 9001 9002 9003 9004 --harnesses all --reps 1
done
