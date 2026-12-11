"""Mini Data Agent environment: read-only SQLite databases, tools and tasks.

The environment owns database state and the raw event log. Harnesses decide
which parts of that log the model sees (see harness.py).
"""
from __future__ import annotations

import random
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

TOOLS = ("list_tables", "inspect_schema", "execute_sql", "submit_result")

MAX_SHOWN_ROWS = 10        # rows rendered in an observation
MAX_RESULT_ROWS = 1000     # rows fetched from a query at all
QUERY_TIMEOUT_S = 2.0


# --- Events -------------------------------------------------------------------
@dataclass
class Event:
    """One raw tool call and its outcome, independent of any harness."""
    tool: str
    arg: str | None
    ok: bool
    observation: str          # raw rendered observation or raw database error
    columns: list[str] | None = None
    rows: list[tuple] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"tool": self.tool, "arg": self.arg, "ok": self.ok,
                "observation": self.observation, "columns": self.columns,
                "rows": [list(r) for r in self.rows] if self.rows is not None else None}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Event":
        rows = [tuple(r) for r in d["rows"]] if d.get("rows") is not None else None
        return cls(d["tool"], d.get("arg"), d["ok"], d["observation"], d.get("columns"), rows)


# --- Tasks --------------------------------------------------------------------
@dataclass
class Task:
    task_id: str
    template: str
    seed: int
    question: str
    tables: dict[str, tuple[list[tuple[str, str]], list[tuple]]]  # name -> (schema, rows)
    reference_sql: str
    ordered: bool = False      # whether row order matters for correctness

    def build_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        for name, (schema, rows) in self.tables.items():
            cols = ", ".join(f"{c} {t}" for c, t in schema)
            conn.execute(f"CREATE TABLE {name} ({cols})")
            ph = ", ".join("?" for _ in schema)
            conn.executemany(f"INSERT INTO {name} VALUES ({ph})", rows)
        conn.commit()
        return conn


FIRST_NAMES = ["Alice", "Bob", "Chen", "Dana", "Erik", "Fatima", "Goran", "Hana",
               "Ivan", "Julia", "Karim", "Lena", "Mats", "Nora", "Omar", "Petra"]


def revenue_per_customer(seed: int) -> Task:
    """Aggregation: total order amount per customer_id."""
    rng = random.Random(seed)
    n_cust = rng.randint(4, 7)
    names = rng.sample(FIRST_NAMES, n_cust)
    customers = [(i + 1, names[i]) for i in range(n_cust)]
    orders = []
    for oid in range(1, rng.randint(10, 18) + 1):
        cid = rng.randint(1, n_cust)
        orders.append((oid, cid, rng.randint(1, 40) * 5))
    return Task(
        task_id=f"revenue_per_customer-{seed}",
        template="revenue_per_customer",
        seed=seed,
        question="Calculate total revenue per customer. Return customer_id and total revenue.",
        tables={
            "customers": ([("id", "INTEGER"), ("name", "TEXT")], customers),
            "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER")], orders),
        },
        reference_sql="SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id",
    )


# --- Harder templates (iteration 02) ------------------------------------------------
# Each generator draws random data and retries (deterministically, from the same
# rng) until the instance satisfies constraints that make the question unambiguous
# and make typical wrong queries produce a different table.

CUSTOMERS_SCHEMA = [("id", "INTEGER"), ("name", "TEXT")]
ORDERS_SCHEMA = [("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER")]
MAX_TRIES = 1000


def _customers(rng: random.Random, n: int) -> list[tuple]:
    names = rng.sample(FIRST_NAMES, n)
    return [(i + 1, names[i]) for i in range(n)]


def _orders(rng: random.Random, customer_ids: list[int], n_orders: int) -> list[tuple]:
    return [(oid, rng.choice(customer_ids), rng.randint(1, 40) * 5)
            for oid in range(1, n_orders + 1)]


def _totals(orders: list[tuple]) -> dict[int, int]:
    totals: dict[int, int] = {}
    for _, cid, amount in orders:
        totals[cid] = totals.get(cid, 0) + amount
    return totals


def _counts(orders: list[tuple]) -> dict[int, int]:
    counts: dict[int, int] = {}
    for _, cid, _ in orders:
        counts[cid] = counts.get(cid, 0) + 1
    return counts


def _shop_task(template: str, seed: int, question: str, customers, orders,
               reference_sql: str, ordered: bool = False) -> Task:
    return Task(task_id=f"{template}-{seed}", template=template, seed=seed, question=question,
                tables={"customers": (CUSTOMERS_SCHEMA, customers),
                        "orders": (ORDERS_SCHEMA, orders)},
                reference_sql=reference_sql, ordered=ordered)


def revenue_by_name(seed: int) -> Task:
    """T1. Join: total revenue per customer name. Every customer has orders."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(4, 7))
        orders = _orders(rng, [c[0] for c in customers], rng.randint(10, 18))
        if len(_counts(orders)) == len(customers):
            break
    else:
        raise RuntimeError("generator failed")
    return _shop_task(
        "revenue_by_name", seed,
        "Calculate total revenue per customer. Return the customer's name and total revenue.",
        customers, orders,
        "SELECT customers.name, SUM(orders.amount) FROM customers "
        "JOIN orders ON customers.id = orders.customer_id GROUP BY customers.id")


def frequent_customers(seed: int) -> Task:
    """T2. HAVING: customers with more than N orders.

    N equals the order count of some customer, so `>= N` gives a different answer
    than `> N`, and at least one customer has more than N orders."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(4, 7))
        orders = _orders(rng, [c[0] for c in customers], rng.randint(12, 20))
        counts = sorted(set(_counts(orders).values()))
        candidates = [n for n in counts if n >= 2 and n < counts[-1]]
        if candidates:
            n = rng.choice(candidates)
            break
    else:
        raise RuntimeError("generator failed")
    return _shop_task(
        "frequent_customers", seed,
        f"Which customers placed more than {n} orders? Return customer_id and their number of orders.",
        customers, orders,
        f"SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id HAVING COUNT(*) > {n}")


def top_customers(seed: int) -> Task:
    """T3. ORDER BY + LIMIT: top 3 customers by revenue, highest first.

    The four highest totals are distinct (no ties), and the top 3 are neither the
    three lowest customer ids nor listed in increasing id order, so a missing or
    wrong ORDER BY gives a different table."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(5, 7))
        orders = _orders(rng, [c[0] for c in customers], rng.randint(12, 20))
        totals = _totals(orders)
        ranked = sorted(totals, key=lambda c: -totals[c])
        if len(ranked) < 4:
            continue
        top4 = [totals[c] for c in ranked[:4]]
        top3 = ranked[:3]
        if len(set(top4)) == 4 and top3 != sorted(top3) and sorted(top3) != sorted(totals)[:3]:
            break
    else:
        raise RuntimeError("generator failed")
    return _shop_task(
        "top_customers", seed,
        "Which 3 customers have the highest total revenue? List them from highest to lowest. "
        "Return customer_id and total revenue.",
        customers, orders,
        "SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id "
        "ORDER BY total DESC LIMIT 3",
        ordered=True)


def revenue_including_inactive(seed: int) -> Task:
    """T4. LEFT JOIN + COALESCE: customers without orders must appear with 0."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(5, 7))
        n_active = len(customers) - rng.randint(1, 2)
        # Random subset, so inactive customers are not simply the highest ids.
        active_ids = rng.sample([c[0] for c in customers], n_active)
        orders = _orders(rng, active_ids, rng.randint(10, 18))
        if len(_counts(orders)) == len(active_ids):
            break
    else:
        raise RuntimeError("generator failed")
    return _shop_task(
        "revenue_including_inactive", seed,
        "Calculate total revenue per customer, including customers who have placed no orders "
        "(their total revenue is 0). Return customer_id and total revenue.",
        customers, orders,
        "SELECT customers.id, COALESCE(SUM(orders.amount), 0) FROM customers "
        "LEFT JOIN orders ON customers.id = orders.customer_id GROUP BY customers.id")


def _items_task(seed: int, template: str, item_key: str) -> Task:
    """Three tables, computed amount: revenue = SUM(quantity * unit_price).

    `item_key` is the name of order_items' first column. Changing it does not
    change the random draws, so twins share their data exactly."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(4, 6))
        cids = [c[0] for c in customers]
        orders = [(oid, rng.choice(cids)) for oid in range(1, rng.randint(8, 12) + 1)]
        items, iid = [], 1
        for oid, _ in orders:
            for _ in range(rng.randint(1, 3)):
                items.append((iid, oid, rng.randint(1, 5), rng.randint(2, 30) * 5))
                iid += 1
        if len({cid for _, cid in orders}) == len(customers) and any(q > 1 for _, _, q, _ in items):
            break
    else:
        raise RuntimeError("generator failed")
    return Task(
        task_id=f"{template}-{seed}", template=template, seed=seed,
        question="Calculate total revenue per customer, where revenue is quantity times unit price, "
                 "summed over all order items. Return customer_id and total revenue.",
        tables={
            "customers": (CUSTOMERS_SCHEMA, customers),
            "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER")], orders),
            "order_items": ([(item_key, "INTEGER"), ("order_id", "INTEGER"), ("quantity", "INTEGER"),
                             ("unit_price", "INTEGER")], items),
        },
        reference_sql="SELECT orders.customer_id, SUM(order_items.quantity * order_items.unit_price) "
                      "FROM orders JOIN order_items ON orders.id = order_items.order_id "
                      "GROUP BY orders.customer_id")


def revenue_from_items(seed: int) -> Task:
    """T5 / A1. Three tables; order_items has an `id` column."""
    return _items_task(seed, "revenue_from_items", "id")


def revenue_from_items_lineno(seed: int) -> Task:
    """A2 (iteration 02b). Twin of revenue_from_items: identical data, but the first
    column of order_items is `line_no`, so a join on `order_items.id` is an error."""
    return _items_task(seed, "revenue_from_items_lineno", "line_no")


# Simplified, exactly representable rates (not real exchange rates).
EXCHANGE_RATES = [("EUR", 1.0), ("USD", 0.5), ("GBP", 2.0), ("SEK", 0.25)]


def revenue_in_eur(seed: int) -> Task:
    """B1 (iteration 02b). Currency conversion via an exchange_rates table.

    Silent trap: SUM(amount) runs and ignores currencies. Every customer has
    orders, and at least two customers have orders in a non-EUR currency."""
    rng = random.Random(seed)
    currencies = [c for c, _ in EXCHANGE_RATES]
    for _ in range(MAX_TRIES):
        customers = _customers(rng, rng.randint(4, 6))
        cids = [c[0] for c in customers]
        orders = [(oid, rng.choice(cids), rng.randint(1, 40) * 5, rng.choice(currencies))
                  for oid in range(1, rng.randint(10, 16) + 1)]
        non_eur = {cid for _, cid, _, cur in orders if cur != "EUR"}
        if len({o[1] for o in orders}) == len(customers) and len(non_eur) >= 2:
            break
    else:
        raise RuntimeError("generator failed")
    return Task(
        task_id=f"revenue_in_eur-{seed}", template="revenue_in_eur", seed=seed,
        question="Calculate total revenue per customer in EUR, converting each order with the "
                 "exchange rates in the database. Return customer_id and total revenue in EUR.",
        tables={
            "customers": (CUSTOMERS_SCHEMA, customers),
            "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER"),
                        ("currency", "TEXT")], orders),
            "exchange_rates": ([("currency", "TEXT"), ("rate_to_eur", "REAL")], list(EXCHANGE_RATES)),
        },
        reference_sql="SELECT orders.customer_id, SUM(orders.amount * exchange_rates.rate_to_eur) "
                      "FROM orders JOIN exchange_rates ON orders.currency = exchange_rates.currency "
                      "GROUP BY orders.customer_id")


STATUS_NAMES = ["pending", "shipped", "cancelled", "returned"]


def shipped_revenue(seed: int) -> Task:
    """B2 (iteration 02b). Status filter via an order_statuses lookup table.

    Silent traps: no filter at all, or guessing a status id. The ids are shuffled
    per seed and 'shipped' never has id 1. Every customer has a shipped order, and
    at least two customers have orders that are not shipped."""
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        ids = rng.sample(range(1, len(STATUS_NAMES) + 1), len(STATUS_NAMES))
        statuses = sorted(zip(ids, STATUS_NAMES))
        shipped = dict((n, i) for i, n in statuses)["shipped"]
        if shipped == 1:
            continue
        customers = _customers(rng, rng.randint(4, 6))
        cids = [c[0] for c in customers]
        orders = [(oid, rng.choice(cids), rng.randint(1, 40) * 5,
                   shipped if rng.random() < 0.5 else rng.choice(ids))
                  for oid in range(1, rng.randint(12, 18) + 1)]
        with_shipped = {cid for _, cid, _, st in orders if st == shipped}
        with_other = {cid for _, cid, _, st in orders if st != shipped}
        if len(with_shipped) == len(customers) and len(with_other) >= 2:
            break
    else:
        raise RuntimeError("generator failed")
    return Task(
        task_id=f"shipped_revenue-{seed}", template="shipped_revenue", seed=seed,
        question="Calculate total revenue per customer from orders that have been shipped. "
                 "Return customer_id and total revenue.",
        tables={
            "customers": (CUSTOMERS_SCHEMA, customers),
            "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER"),
                        ("status_id", "INTEGER")], orders),
            "order_statuses": ([("id", "INTEGER"), ("name", "TEXT")], statuses),
        },
        reference_sql="SELECT orders.customer_id, SUM(orders.amount) FROM orders "
                      "JOIN order_statuses ON orders.status_id = order_statuses.id "
                      "WHERE order_statuses.name = 'shipped' GROUP BY orders.customer_id")


TEMPLATES = {
    "revenue_per_customer": revenue_per_customer,
    "revenue_by_name": revenue_by_name,
    "frequent_customers": frequent_customers,
    "top_customers": top_customers,
    "revenue_including_inactive": revenue_including_inactive,
    "revenue_from_items": revenue_from_items,
    "revenue_from_items_lineno": revenue_from_items_lineno,
    "revenue_in_eur": revenue_in_eur,
    "shipped_revenue": shipped_revenue,
}


def make_task(template: str, seed: int) -> Task:
    """Development templates only. Held-out test templates (harness_lab.heldout)
    are deliberately not reachable from here (protocol decision P1)."""
    if template not in TEMPLATES:
        raise KeyError(f"unknown development template {template!r} "
                       "(held-out test templates cannot be run before the protocol is frozen)")
    return TEMPLATES[template](seed)


# --- Environment ----------------------------------------------------------------
_READ_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}


def _authorizer(action, *_):
    return sqlite3.SQLITE_OK if action in _READ_ACTIONS else sqlite3.SQLITE_DENY


class Environment:
    def __init__(self, task: Task):
        self.task = task
        self.conn = task.build_db()
        self.conn.execute("PRAGMA query_only = ON")
        self.conn.set_authorizer(_authorizer)
        self.events: list[Event] = []
        self.last_result: tuple[list[str], list[tuple]] | None = None
        self.submitted: tuple[list[str], list[tuple]] | None = None
        self.done = False

    # Tools ---------------------------------------------------------------------
    def step(self, tool: str, arg: str | None = None) -> Event:
        if self.done:
            raise RuntimeError("episode already finished")
        handler = {"list_tables": self._list_tables, "inspect_schema": self._inspect_schema,
                   "execute_sql": self._execute_sql, "submit_result": self._submit}[tool]
        event = handler(arg)
        self.events.append(event)
        return event

    def _list_tables(self, _arg):
        names = sorted(self.task.tables)
        return Event("list_tables", None, True, ", ".join(names))

    def _inspect_schema(self, arg):
        table = (arg or "").strip().strip("`\"'")
        if table not in self.task.tables:
            return Event("inspect_schema", arg, False, f"no such table: {table}")
        schema = self.task.tables[table][0]
        return Event("inspect_schema", arg, True, ", ".join(f"{c} {t}" for c, t in schema))

    def _execute_sql(self, arg):
        query = (arg or "").strip()
        if not query:
            return Event("execute_sql", arg, False, "empty query")
        deadline = time.monotonic() + QUERY_TIMEOUT_S
        self.conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 10_000)
        try:
            cur = self.conn.execute(query)
            rows = cur.fetchmany(MAX_RESULT_ROWS + 1)
            cols = [d[0] for d in cur.description] if cur.description else []
        except sqlite3.Error as e:
            msg = "query timed out" if "interrupted" in str(e) else str(e)
            return Event("execute_sql", arg, False, msg)
        except Warning as e:  # e.g. multiple statements
            return Event("execute_sql", arg, False, str(e))
        finally:
            self.conn.set_progress_handler(None, 0)
        if len(rows) > MAX_RESULT_ROWS:
            return Event("execute_sql", arg, False, f"result exceeds {MAX_RESULT_ROWS} rows")
        self.last_result = (cols, rows)
        return Event("execute_sql", arg, True, render_table(cols, rows), cols, rows)

    def _submit(self, _arg):
        self.done = True
        if self.last_result is None:
            return Event("submit_result", None, False, "no successful query result to submit")
        self.submitted = self.last_result
        return Event("submit_result", None, True, f"submitted {len(self.last_result[1])} rows")

    # Ground truth (never shown to the agent) -----------------------------------
    def reference_result(self) -> tuple[list[str], list[tuple]]:
        cur = self.task.build_db().execute(self.task.reference_sql)
        return [d[0] for d in cur.description], cur.fetchall()


def render_table(cols: list[str], rows: list[tuple]) -> str:
    lines = [" | ".join(cols)]
    lines += [" | ".join(str(v) for v in r) for r in rows[:MAX_SHOWN_ROWS]]
    if len(rows) > MAX_SHOWN_ROWS:
        lines.append(f"... ({len(rows)} rows total)")
    else:
        lines.append(f"({len(rows)} rows)")
    return "\n".join(lines)


# --- Evaluator --------------------------------------------------------------------
def _norm(v, tol_digits: int):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), tol_digits)
    return v


def tables_match(pred: list[tuple], ref: list[tuple], ordered: bool = False,
                 tol_digits: int = 6) -> bool:
    """Deterministic comparison: positional columns, row multiplicity, optional order."""
    if len(pred) != len(ref):
        return False
    if any(len(p) != len(r) for p, r in zip(pred, ref)) or (pred and len(pred[0]) != len(ref[0])):
        return False
    p = [tuple(_norm(v, tol_digits) for v in row) for row in pred]
    r = [tuple(_norm(v, tol_digits) for v in row) for row in ref]
    if ordered:
        return p == r
    key = lambda row: tuple((type(v).__name__, v) for v in row)
    return sorted(p, key=key) == sorted(r, key=key)


def evaluate(env: Environment) -> bool:
    if env.submitted is None:
        return False
    _, ref_rows = env.reference_result()
    if getattr(env.task, "any_column_order", False):   # Spider tasks (spider.py)
        from .spider import match_any_column_order
        return match_any_column_order(env.submitted[1], ref_rows, env.task.ordered)
    return tables_match(env.submitted[1], ref_rows, env.task.ordered)
