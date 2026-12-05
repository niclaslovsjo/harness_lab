"""Held-out test templates: correctness checks WITHOUT running any harness.

For every template and many test seeds: the reference query matches an answer
computed independently in Python, and typical wrong queries are graded wrong.
"""
from decimal import ROUND_HALF_UP, Decimal

import pytest

from harness_lab.environment import TEMPLATES, Environment, evaluate, make_task, tables_match
from harness_lab.heldout import HELDOUT_TEMPLATES, TEST_SEEDS

SEEDS = list(TEST_SEEDS)[:40]


def mk(name, seed):
    return HELDOUT_TEMPLATES[name](seed)


def rows(t, sql):
    return t.build_db().execute(sql).fetchall()


def correct(t, sql):
    env = Environment(t)
    assert env.step("execute_sql", sql).ok, sql
    env.step("submit_result")
    return evaluate(env)


def tab(t, name):
    return t.tables[name][1]


def half_up(x, places):
    return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def test_registry_is_separate():
    assert len(HELDOUT_TEMPLATES) == 12
    assert not set(HELDOUT_TEMPLATES) & set(TEMPLATES)
    with pytest.raises(KeyError, match="held-out"):
        make_task("large_orders", 9001)
    assert min(TEST_SEEDS) == 9001


@pytest.mark.parametrize("name", sorted(HELDOUT_TEMPLATES))
def test_deterministic_and_seed_dependent(name):
    assert mk(name, 9001).tables == mk(name, 9001).tables
    assert mk(name, 9001).tables != mk(name, 9002).tables or mk(name, 9001).question != mk(name, 9002).question


@pytest.mark.parametrize("seed", SEEDS)
def test_large_orders(seed):
    t = mk("large_orders", seed)
    x = int(t.question.split("greater than ")[1].split(".")[0])
    exp = [(o[0], o[2]) for o in tab(t, "orders") if o[2] > x]
    assert exp and tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, f"SELECT id, amount FROM orders WHERE amount >= {x}")
    assert not correct(t, f"SELECT id FROM orders WHERE amount > {x}")


@pytest.mark.parametrize("seed", SEEDS)
def test_books_per_genre(seed):
    t = mk("books_per_genre", seed)
    g = dict(tab(t, "genres"))
    exp = {}
    for _, _, gid in tab(t, "books"):
        exp[g[gid]] = exp.get(g[gid], 0) + 1
    assert tables_match(rows(t, t.reference_sql), list(exp.items())) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT genre_id, COUNT(*) FROM books GROUP BY genre_id")


@pytest.mark.parametrize("seed", SEEDS)
def test_average_salary_by_department(seed):
    t = mk("average_salary_by_department", seed)
    d = dict(tab(t, "departments"))
    s = {}
    for _, _, did, sal in tab(t, "employees"):
        s.setdefault(d[did], []).append(sal)
    exp = [(k, half_up(sum(v) / len(v), 2)) for k, v in s.items()]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT departments.name, CAST(AVG(salary) AS INTEGER) FROM employees "
                          "JOIN departments ON employees.department_id = departments.id GROUP BY departments.id")
    assert not correct(t, "SELECT departments.name, SUM(salary) FROM employees "
                          "JOIN departments ON employees.department_id = departments.id GROUP BY departments.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_amount_in_month(seed):
    t = mk("amount_in_month", seed)
    prefix = t.reference_sql.split("LIKE '")[1][:7]
    exp = sum(o[2] for o in tab(t, "orders") if o[3].startswith(prefix))
    assert tables_match(rows(t, t.reference_sql), [(exp,)]) and correct(t, t.reference_sql)
    assert correct(t, f"SELECT SUM(amount) FROM orders WHERE strftime('%Y-%m', order_date) = '{prefix}'")
    month = prefix[5:]
    assert not correct(t, f"SELECT SUM(amount) FROM orders WHERE strftime('%m', order_date) = '{month}'")


@pytest.mark.parametrize("seed", SEEDS)
def test_distinct_products_per_customer(seed):
    t = mk("distinct_products_per_customer", seed)
    owner = dict(tab(t, "orders"))
    b = {}
    for oid, pid, _ in tab(t, "order_lines"):
        b.setdefault(owner[oid], set()).add(pid)
    exp = [(c, len(v)) for c, v in b.items()]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT orders.customer_id, COUNT(*) FROM orders JOIN order_lines "
                          "ON orders.id = order_lines.order_id GROUP BY orders.customer_id")


@pytest.mark.parametrize("seed", SEEDS)
def test_most_expensive_per_category(seed):
    t = mk("most_expensive_per_category", seed)
    best = {}
    for _, n, c, p in tab(t, "products"):
        if c not in best or p > best[c][1]:
            best[c] = (n, p)
    exp = [(c, v[0]) for c, v in best.items()]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert correct(t, "SELECT category, name FROM products p WHERE price = (SELECT MAX(price) FROM products WHERE category = p.category)")
    assert not correct(t, "SELECT category, name, MAX(price) FROM products GROUP BY category")
    assert not correct(t, "SELECT category, MIN(name) FROM products GROUP BY category") or \
        all(min(n for _, n, c2, _ in tab(t, "products") if c2 == c) == v[0] for c, v in best.items())


@pytest.mark.parametrize("seed", SEEDS)
def test_readers_without_loans(seed):
    t = mk("readers_without_loans", seed)
    active = {l[1] for l in tab(t, "loans")}
    exp = [m for m in tab(t, "members") if m[0] not in active]
    assert exp and tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert correct(t, "SELECT m.id, m.name FROM members m LEFT JOIN loans l ON m.id = l.member_id WHERE l.id IS NULL")
    assert not correct(t, "SELECT DISTINCT m.id, m.name FROM members m JOIN loans l ON m.id = l.member_id")


@pytest.mark.parametrize("seed", SEEDS)
def test_employees_in_department(seed):
    t = mk("employees_in_department", seed)
    target = t.question.split("work in the ")[1].split(" department")[0]
    did = next(i for i, n in tab(t, "departments") if n == target)
    exp = [(e[1],) for e in tab(t, "employees") if e[2] == did]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    wrong_id = 1 if did != 1 else 2
    assert not correct(t, f"SELECT name FROM employees WHERE department_id = {wrong_id}")


@pytest.mark.parametrize("seed", SEEDS)
def test_students_per_course(seed):
    t = mk("students_per_course", seed)
    c = dict(tab(t, "courses"))
    exp = {}
    for _, cid in tab(t, "enrollments"):
        exp[c[cid]] = exp.get(c[cid], 0) + 1
    assert tables_match(rows(t, t.reference_sql), list(exp.items())) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT course_id, COUNT(*) FROM enrollments GROUP BY course_id")


@pytest.mark.parametrize("seed", SEEDS)
def test_direct_reports(seed):
    t = mk("direct_reports", seed)
    names = {e[0]: e[1] for e in tab(t, "employees")}
    cnt = {}
    for _, _, m in tab(t, "employees"):
        if m is not None:
            cnt[names[m]] = cnt.get(names[m], 0) + 1
    assert tables_match(rows(t, t.reference_sql), list(cnt.items())) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT manager_id, COUNT(*) FROM employees WHERE manager_id IS NOT NULL GROUP BY manager_id")
    assert not correct(t, "SELECT e.name, COUNT(*) FROM employees e JOIN employees m ON e.manager_id = m.id GROUP BY m.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_sales_share_by_category(seed):
    t = mk("sales_share_by_category", seed)
    cat = {p[0]: p[2] for p in tab(t, "products")}
    tot = {}
    for _, pid, a in tab(t, "sales"):
        tot[cat[pid]] = tot.get(cat[pid], 0) + a
    total = sum(tot.values())
    exp = [(c, half_up(100 * v / total, 1)) for c, v in tot.items()]
    assert tables_match(rows(t, t.reference_sql), exp) and correct(t, t.reference_sql)
    assert not correct(t, "SELECT products.category, 100 * SUM(sales.amount) / (SELECT SUM(amount) FROM sales) "
                          "FROM sales JOIN products ON sales.product_id = products.id GROUP BY products.category")
    assert not correct(t, "SELECT products.category, SUM(sales.amount) FROM sales JOIN products "
                          "ON sales.product_id = products.id GROUP BY products.category")


@pytest.mark.parametrize("seed", SEEDS)
def test_top_selling_products(seed):
    t = mk("top_selling_products", seed)
    assert t.ordered
    names = dict(tab(t, "products"))
    u = {}
    for _, pid, q in tab(t, "sales"):
        u[names[pid]] = u.get(names[pid], 0) + q
    exp = sorted(u.items(), key=lambda kv: -kv[1])[:2]
    assert tables_match(rows(t, t.reference_sql), exp, ordered=True) and correct(t, t.reference_sql)
    base = "SELECT products.name, SUM(sales.quantity) AS units FROM sales JOIN products ON sales.product_id = products.id GROUP BY products.id"
    assert not correct(t, base + " ORDER BY units ASC LIMIT 2")
    assert not correct(t, base + " LIMIT 2")
    assert not correct(t, base + " ORDER BY units DESC")
