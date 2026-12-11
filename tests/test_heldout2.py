"""Replication templates (P12): correctness checks WITHOUT running any harness.

For every template and many test seeds: the reference query matches an answer
computed independently in Python, and typical wrong queries are graded wrong.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest

from harness_lab.environment import TEMPLATES, Environment, evaluate, tables_match
from harness_lab.heldout import HELDOUT_TEMPLATES
from harness_lab.heldout2 import REPLICATION_TEMPLATES

SEEDS = list(range(9001, 9041))


def mk(name, seed):
    return REPLICATION_TEMPLATES[name](seed)


def rows(t, sql):
    return t.build_db().execute(sql).fetchall()


def correct(t, sql):
    env = Environment(t)
    assert env.step("execute_sql", sql).ok, sql
    env.step("submit_result")
    return evaluate(env)


def tab(t, name):
    return t.tables[name][1]


def test_registry_is_separate():
    assert len(REPLICATION_TEMPLATES) == 12
    assert not set(REPLICATION_TEMPLATES) & set(TEMPLATES)
    assert not set(REPLICATION_TEMPLATES) & set(HELDOUT_TEMPLATES)


@pytest.mark.parametrize("name", sorted(REPLICATION_TEMPLATES))
def test_deterministic_and_seed_dependent(name):
    assert mk(name, 9001).tables == mk(name, 9001).tables
    assert mk(name, 9001).tables != mk(name, 9002).tables or mk(name, 9001).question != mk(name, 9002).question


@pytest.mark.parametrize("seed", SEEDS)
def test_guests_from_country(seed):
    t = mk("guests_from_country", seed)
    c = t.question.split("come from ")[1].rstrip(".")
    exp = [(g[1],) for g in tab(t, "guests") if g[2] == c]
    assert exp and tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT name FROM guests")
    assert not correct(t, f"SELECT id, name FROM guests WHERE country = '{c}'")


@pytest.mark.parametrize("seed", SEEDS)
def test_highest_room_price(seed):
    t = mk("highest_room_price", seed)
    exp = [(max(r[3] for r in tab(t, "rooms")),)]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT MAX(room_number) FROM rooms")


@pytest.mark.parametrize("seed", SEEDS)
def test_prolific_authors(seed):
    t = mk("prolific_authors", seed)
    names = dict(tab(t, "authors"))
    cnt = {}
    for _, _, a in tab(t, "books"):
        cnt[a] = cnt.get(a, 0) + 1
    exp = [(names[a],) for a, v in cnt.items() if v > 2]
    assert exp and tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT authors.name FROM authors JOIN books ON books.author_id = authors.id "
                          "GROUP BY authors.id HAVING COUNT(*) >= 2")
    assert not correct(t, "SELECT author_id FROM books GROUP BY author_id HAVING COUNT(*) > 2")


@pytest.mark.parametrize("seed", SEEDS)
def test_loans_per_member(seed):
    t = mk("loans_per_member", seed)
    cnt = {m[0]: 0 for m in tab(t, "members")}
    for _, mid, _ in tab(t, "loans"):
        cnt[mid] += 1
    names = dict(tab(t, "members"))
    exp = [(names[m], v) for m, v in cnt.items()]
    assert 0 in cnt.values()
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT members.name, COUNT(*) FROM members JOIN loans ON loans.member_id = members.id "
                          "GROUP BY members.id")
    assert not correct(t, "SELECT members.name, COUNT(*) FROM members LEFT JOIN loans "
                          "ON loans.member_id = members.id GROUP BY members.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_salary_per_office_city(seed):
    t = mk("salary_per_office_city", seed)
    city = dict(tab(t, "offices"))
    office = {d[0]: d[2] for d in tab(t, "departments")}
    tot = {}
    for _, _, d, s in tab(t, "employees"):
        tot[city[office[d]]] = tot.get(city[office[d]], 0) + s
    assert tables_match(rows(t, t.reference_sql), list(tot.items())) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT departments.name, SUM(employees.salary) FROM employees JOIN departments "
                          "ON employees.department_id = departments.id GROUP BY departments.id")
    assert not correct(t, "SELECT offices.city, SUM(employees.salary) FROM employees JOIN offices "
                          "ON employees.department_id = offices.id GROUP BY offices.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_all_people_names(seed):
    t = mk("all_people_names", seed)
    exp = [(n,) for n in {m[1] for m in tab(t, "members")} | {s[1] for s in tab(t, "staff")}]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT name FROM members UNION ALL SELECT name FROM staff")
    assert not correct(t, "SELECT name FROM members")


@pytest.mark.parametrize("seed", SEEDS)
def test_second_highest_salary(seed):
    t = mk("second_highest_salary", seed)
    s = sorted({e[3] for e in tab(t, "employees")}, reverse=True)
    assert tables_match(rows(t, t.reference_sql), [(s[1],)]) and correct(t, t.reference_sql)
    assert correct(t, "SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1")
    assert not correct(t, "SELECT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1")


@pytest.mark.parametrize("seed", SEEDS)
def test_above_department_average(seed):
    t = mk("above_department_average", seed)
    emps = tab(t, "employees")
    by = {}
    for e in emps:
        by.setdefault(e[2], []).append(e[3])
    exp = [(e[1],) for e in emps if e[3] * len(by[e[2]]) > sum(by[e[2]])]
    assert exp and tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT name FROM employees WHERE salary > (SELECT AVG(salary) FROM employees)")


@pytest.mark.parametrize("seed", SEEDS)
def test_guest_countries(seed):
    t = mk("guest_countries", seed)
    exp = [(c,) for c in {g[2] for g in tab(t, "guests")}]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT country FROM guests")


@pytest.mark.parametrize("seed", SEEDS)
def test_nights_per_guest(seed):
    t = mk("nights_per_guest", seed)
    names = {g[0]: g[1] for g in tab(t, "guests")}
    tot = {}
    for _, gid, a, b in tab(t, "bookings"):
        tot[names[gid]] = tot.get(names[gid], 0) + (date.fromisoformat(b) - date.fromisoformat(a)).days
    assert tables_match(rows(t, t.reference_sql), list(tot.items())) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT guests.name, SUM(CAST(substr(check_out, 9, 2) AS INTEGER) - "
                          "CAST(substr(check_in, 9, 2) AS INTEGER)) FROM bookings JOIN guests "
                          "ON bookings.guest_id = guests.id GROUP BY guests.id")
    assert not correct(t, "SELECT guests.name, COUNT(*) FROM bookings JOIN guests "
                          "ON bookings.guest_id = guests.id GROUP BY guests.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_average_order_total(seed):
    t = mk("average_order_total", seed)
    tot = {}
    for oid, _, q, p in tab(t, "order_lines"):
        tot[oid] = tot.get(oid, 0) + q * p
    avg = sum(tot.values()) / len(tot)
    exp = float(Decimal(str(avg)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    assert tables_match(rows(t, t.reference_sql), [(exp,)]) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT ROUND(AVG(quantity * unit_price), 2) FROM order_lines")


@pytest.mark.parametrize("seed", SEEDS)
def test_top_student_in_course(seed):
    t = mk("top_student_in_course", seed)
    title = t.question.split("in the ")[1].split(" course")[0]
    cid = next(c for c, n in tab(t, "courses") if n == title)
    names = dict(tab(t, "students"))
    best = max((g for g in tab(t, "grades") if g[1] == cid), key=lambda g: g[2])
    assert tables_match(rows(t, t.reference_sql), [(names[best[0]], best[2])]) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT students.name, grades.grade FROM grades JOIN students "
                          "ON grades.student_id = students.id ORDER BY grades.grade DESC LIMIT 1")
