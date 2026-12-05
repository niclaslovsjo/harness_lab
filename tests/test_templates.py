"""Iteration 02 templates: the reference query is right, typical mistakes are graded wrong.

For every template and many seeds we check:
1. The reference query matches an answer computed independently in Python.
2. Typical wrong queries produce a table that the evaluator rejects. If a wrong
   query were accepted, the template would be easier than intended.
"""
import pytest

from harness_lab.environment import Environment, evaluate, make_task, tables_match

SEEDS = list(range(1101, 1105)) + list(range(2000, 2040))  # iteration seeds + extra coverage


def rows(task, sql):
    return task.build_db().execute(sql).fetchall()


def graded_correct(task, sql) -> bool:
    env = Environment(task)
    assert env.step("execute_sql", sql).ok, sql
    env.step("submit_result")
    return evaluate(env)


def table(task, name):
    return task.tables[name][1]


def totals(orders):
    out = {}
    for _, cid, amount in orders:
        out[cid] = out.get(cid, 0) + amount
    return out


def counts(orders):
    out = {}
    for _, cid, _ in orders:
        out[cid] = out.get(cid, 0) + 1
    return out


@pytest.mark.parametrize("seed", SEEDS)
def test_revenue_by_name(seed):
    t = make_task("revenue_by_name", seed)
    names = dict(table(t, "customers"))
    expected = [(names[c], v) for c, v in totals(table(t, "orders")).items()]
    assert tables_match(rows(t, t.reference_sql), expected)
    assert graded_correct(t, t.reference_sql)
    # Wrong: id instead of name; count instead of sum.
    assert not graded_correct(t, "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id")
    assert not graded_correct(t, "SELECT customers.name, COUNT(*) FROM customers JOIN orders "
                                 "ON customers.id = orders.customer_id GROUP BY customers.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_frequent_customers(seed):
    t = make_task("frequent_customers", seed)
    n = int(t.question.split("more than ")[1].split()[0])
    c = counts(table(t, "orders"))
    expected = [(cid, k) for cid, k in c.items() if k > n]
    assert expected and len(expected) < len(table(t, "customers"))
    assert tables_match(rows(t, t.reference_sql), expected)
    assert graded_correct(t, t.reference_sql)
    # Wrong: >= instead of >; no filter at all.
    assert not graded_correct(t, f"SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id HAVING COUNT(*) >= {n}")
    assert not graded_correct(t, "SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id")


@pytest.mark.parametrize("seed", SEEDS)
def test_top_customers(seed):
    t = make_task("top_customers", seed)
    assert t.ordered
    tot = totals(table(t, "orders"))
    expected = sorted(tot.items(), key=lambda kv: -kv[1])[:3]
    assert tables_match(rows(t, t.reference_sql), expected, ordered=True)
    assert graded_correct(t, t.reference_sql)
    base = "SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id"
    # Wrong: no ORDER BY; ascending; right rows but ordered by id; no LIMIT.
    assert not graded_correct(t, base + " LIMIT 3")
    assert not graded_correct(t, base + " ORDER BY total ASC LIMIT 3")
    top_ids = ", ".join(str(cid) for cid, _ in expected)
    assert not graded_correct(t, base + f" HAVING customer_id IN ({top_ids}) ORDER BY customer_id")
    assert not graded_correct(t, base + " ORDER BY total DESC")


@pytest.mark.parametrize("seed", SEEDS)
def test_revenue_including_inactive(seed):
    t = make_task("revenue_including_inactive", seed)
    tot = totals(table(t, "orders"))
    ids = [c for c, _ in table(t, "customers")]
    assert any(c not in tot for c in ids), "needs at least one customer without orders"
    expected = [(c, tot.get(c, 0)) for c in ids]
    assert tables_match(rows(t, t.reference_sql), expected)
    assert graded_correct(t, t.reference_sql)
    # Wrong: inner join (drops inactive); LEFT JOIN without COALESCE (NULL instead of 0).
    assert not graded_correct(t, "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id")
    assert not graded_correct(t, "SELECT customers.id, SUM(orders.amount) FROM customers "
                                 "LEFT JOIN orders ON customers.id = orders.customer_id GROUP BY customers.id")


@pytest.mark.parametrize("seed", SEEDS)
def test_revenue_from_items(seed):
    t = make_task("revenue_from_items", seed)
    owner = dict(table(t, "orders"))
    expected = {}
    for _, oid, q, p in table(t, "order_items"):
        expected[owner[oid]] = expected.get(owner[oid], 0) + q * p
    assert tables_match(rows(t, t.reference_sql), list(expected.items()))
    assert graded_correct(t, t.reference_sql)
    join = "FROM orders JOIN order_items ON orders.id = order_items.order_id GROUP BY orders.customer_id"
    # Wrong: price without quantity; quantity without price; counting items.
    assert not graded_correct(t, f"SELECT orders.customer_id, SUM(unit_price) {join}")
    assert not graded_correct(t, f"SELECT orders.customer_id, SUM(quantity) {join}")
    assert not graded_correct(t, f"SELECT orders.customer_id, COUNT(*) {join}")


@pytest.mark.parametrize("template", ["revenue_by_name", "frequent_customers", "top_customers",
                                      "revenue_including_inactive", "revenue_from_items"])
def test_deterministic_and_seed_dependent(template):
    a, b, c = make_task(template, 1101), make_task(template, 1101), make_task(template, 1102)
    assert a.tables == b.tables and a.question == b.question
    assert a.tables != c.tables


def test_original_template_unchanged():
    """revenue_per_customer must generate exactly what it did in iterations 00-01."""
    import hashlib
    import json
    t = make_task("revenue_per_customer", 1000)
    digest = hashlib.sha256(json.dumps(t.tables, sort_keys=True).encode()).hexdigest()
    assert digest == ORIGINAL_DIGEST


# sha256 of revenue_per_customer(1000).tables at commit 1f3f7ff (iterations 00-01).
ORIGINAL_DIGEST = "10eea5d779cd88912fe7d60a9c83aba744288a7fc4dfb626e85664dcf0b27365"
