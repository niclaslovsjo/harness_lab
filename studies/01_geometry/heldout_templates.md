# Held-out test templates (protocol decision P1)

**Status:** Designed and committed before iteration 03. **Never run** (no episodes, no probes) before the protocol is frozen. No template is excluded because of its results.

Approval: delegated by the project owner on 2026-12-05 ("free rein for a few iterations, following the repository's rules").

---

## Why these exist

During development we chose tasks *because* they made harnesses differ (iterations 01–02b). Testing the final hypothesis on new seeds of those same templates would only show that the geometry works on problem structures we had already picked for it. The final test therefore uses **entire task templates that the agent has never seen during development**, designed by a rule written down in advance.

## The design rule

Written before any template was built.

1. **One template per task structure** in the list below. The list covers common kinds of analytical SQL questions. It is not restricted to the structures that made harnesses differ in development (relationship discovery), and it deliberately includes easy structures. If all harnesses solve a test template, that is a valid result, not a reason to drop it.
2. **Mostly new domains.** Development used one domain (customers and orders). Ten of the twelve test templates use other domains (library, school, company staff, products and sales), so that the test is not about one schema.
3. **Unambiguous questions.** Each question states which columns to return, whether order matters, and any rounding. Generators enforce constraints only for that purpose (no ties where order matters, at least one qualifying row, ...) and so that typical wrong queries give a different table.
4. **Difficulty is not tuned.** No template is changed after seeing how any harness performs on it, because no harness is run on it before the freeze.
5. **Defects only.** A template may be changed or removed before the freeze only if its own unit tests reveal a defect (wrong reference query, ambiguous grading), and the change is logged here.
6. **Separate seeds.** Test instances use seeds 9001–9999. Development uses 1000–8999.

## The task structures

| # | Template | Structure | Domain | Question (short) |
|---|---|---|---|---|
| H1 | `large_orders` | Filter on a value | shop | Orders with amount greater than X |
| H2 | `books_per_genre` | Count per group, via lookup | library | Number of books per genre name |
| H3 | `average_salary_by_department` | Average per group, rounding | staff | Average salary per department name, 2 decimals |
| H4 | `amount_in_month` | Date filter, single value | shop | Total order amount in a given month |
| H5 | `distinct_products_per_customer` | Distinct count through a bridge | shop | Number of different products each customer bought |
| H6 | `most_expensive_per_category` | Arg-max per group | products | Most expensive product in each category |
| H7 | `readers_without_loans` | Anti-join | library | Members who never borrowed a book |
| H8 | `employees_in_department` | Lookup by name | staff | Names of employees in department D |
| H9 | `students_per_course` | Many-to-many | school | Number of students per course title |
| H10 | `direct_reports` | Self-join | staff | Number of direct reports per manager name |
| H11 | `sales_share_by_category` | Ratio / percentage | products | Share of sales amount per category, 1 decimal |
| H12 | `top_selling_products` | Top-N with join, ordered | products | Top 2 products by units sold, most first |

## Defect log

*(none)*
