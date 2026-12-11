# Replication templates (protocol P12)

**Status:** Designed 2026-12-11, after the final test, and committed before any harness was run on them. **Never run** before the replication plan ([iteration 06](iterations/06_replication.md)) is committed. No template is excluded because of its results.

Approval: under the mandate delegated by the project owner on 2026-12-11 ("keep going").

---

## Why these exist

The twelve held-out templates of the final test have been used once; their outcomes are known and now serve as calibration data. A replication needs task structures that no harness has seen and that were not chosen with knowledge of how harnesses perform on them.

**Known risk.** The designer has now seen that short memory fails on most multi-table tasks. To limit the influence of that knowledge, the list below follows the same rule as the first held-out set (one template per *new* structure, easy structures included, difficulty not tuned) and was fixed in this file before any generator was written.

## The design rule

The rule of [heldout_templates.md](heldout_templates.md), unchanged:

1. One template per task structure; structures not used by the development templates or the first held-out set. Easy structures are included deliberately.
2. Mostly new domains (a new hotel domain, plus library, staff, shop, school).
3. Unambiguous questions; generators enforce constraints only for that, and so that typical wrong queries give a different table.
4. Difficulty is not tuned: no template is changed after seeing how any harness performs on it.
5. Defects only: a template may be changed before the replication run only if its own unit tests reveal a defect, logged below.
6. Seeds 9001–9004 (the test seed range; these templates have never been run with any seed).

## The task structures

| # | Template | Structure | Domain | Question (short) |
|---|---|---|---|---|
| R1 | `guests_from_country` | Filter on a text value | hotel | Names of guests from country C |
| R2 | `highest_room_price` | Single aggregate | hotel | Highest price per night of any room |
| R3 | `prolific_authors` | Group with HAVING, via lookup | library | Authors with more than 2 books |
| R4 | `loans_per_member` | Outer join with zero counts | library | Loans per member, including members with none |
| R5 | `salary_per_office_city` | Three-table join chain | staff | Total salary per office city |
| R6 | `all_people_names` | Set union without duplicates | library | All names of members and staff, each once |
| R7 | `second_highest_salary` | Distinct ranking, single value | staff | Second highest distinct salary |
| R8 | `above_department_average` | Correlated subquery | staff | Employees earning more than their department's average |
| R9 | `guest_countries` | Distinct values | hotel | Countries guests come from, each once |
| R10 | `nights_per_guest` | Date arithmetic with join | hotel | Total nights booked per guest name |
| R11 | `average_order_total` | Aggregate of aggregates | shop | Average order total, 2 decimals |
| R12 | `top_student_in_course` | Top-1 with filter and two joins | school | Student with the highest grade in course C |

## Defect log

*(none)*
