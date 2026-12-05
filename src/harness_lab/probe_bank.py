"""The Study 01 probe bank: 24 frozen histories on development templates.

A probe is a raw history (real tool calls executed in a development database)
ending at a decision point. Every harness renders the same raw history in its
own way; we read the next-tool distribution and, for 12 probes, the scores of
three fixed SQL candidates. Design and rationale: studies/01_geometry/probe_bank.md.

Only development templates and a development seed are used (never held-out
templates). The bank is frozen before any fingerprint is computed.
"""
from __future__ import annotations

from .environment import Environment, make_task
from .probes import Probe

PROBE_SEED = 1501

# Fixed SQL candidate sets: (correct, loud = produces an error, silent = runs but wrong).
SQL = {
    "rpc": ("SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id",
            "SELECT customer_id, SUM(revenue) FROM orders GROUP BY customer_id",
            "SELECT customer_id, COUNT(amount) FROM orders GROUP BY customer_id"),
    "rbn": ("SELECT customers.name, SUM(orders.amount) FROM customers JOIN orders "
            "ON customers.id = orders.customer_id GROUP BY customers.id",
            "SELECT customer_name, SUM(amount) FROM orders GROUP BY customer_name",
            "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id"),
    "top": ("SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id "
            "ORDER BY total DESC LIMIT 3",
            "SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id "
            "ORDER BY total DESC LIMT 3",
            "SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id LIMIT 3"),
    "inactive": ("SELECT customers.id, COALESCE(SUM(orders.amount), 0) FROM customers LEFT JOIN orders "
                 "ON customers.id = orders.customer_id GROUP BY customers.id",
                 "SELECT customers.id, COALESCE(SUM(orders.total), 0) FROM customers LEFT JOIN orders "
                 "ON customers.id = orders.customer_id GROUP BY customers.id",
                 "SELECT customers.id, SUM(orders.amount) FROM customers JOIN orders "
                 "ON customers.id = orders.customer_id GROUP BY customers.id"),
    "items": ("SELECT orders.customer_id, SUM(order_items.quantity * order_items.unit_price) FROM orders "
              "JOIN order_items ON orders.id = order_items.order_id GROUP BY orders.customer_id",
              "SELECT customer_id, SUM(quantity * unit_price) FROM order_items GROUP BY customer_id",
              "SELECT customers.id, SUM(order_items.quantity * order_items.unit_price) FROM customers "
              "JOIN order_items ON customers.id = order_items.id GROUP BY customers.id"),
    "eur": ("SELECT orders.customer_id, SUM(orders.amount * exchange_rates.rate_to_eur) FROM orders "
            "JOIN exchange_rates ON orders.currency = exchange_rates.currency GROUP BY orders.customer_id",
            "SELECT customer_id, SUM(amount * rate) FROM orders GROUP BY customer_id",
            "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id"),
    "shipped": ("SELECT orders.customer_id, SUM(orders.amount) FROM orders JOIN order_statuses "
                "ON orders.status_id = order_statuses.id WHERE order_statuses.name = 'shipped' "
                "GROUP BY orders.customer_id",
                "SELECT customer_id, SUM(amount) FROM orders WHERE status = 'shipped' GROUP BY customer_id",
                "SELECT customer_id, SUM(amount) FROM orders WHERE status_id IN (1, 2) GROUP BY customer_id"),
}
TEMPLATE = {"rpc": "revenue_per_customer", "rbn": "revenue_by_name", "top": "top_customers",
            "inactive": "revenue_including_inactive", "items": "revenue_from_items",
            "eur": "revenue_in_eur", "shipped": "shipped_revenue"}

L = ("list_tables", None)


def I(table):  # noqa: E743
    return ("inspect_schema", table)


def X(sql):
    return ("execute_sql", sql)


# (probe id, kind, task key, history, argument probe?)
SPEC = [
    # Information discovery: what to look at next.
    ("P01", "discovery", "rpc", [], False),
    ("P02", "discovery", "items", [L], False),
    ("P03", "discovery", "items", [L, I("order_items")], True),
    ("P04", "discovery", "shipped", [L, I("orders")], True),
    ("P05", "discovery", "rbn", [L, I("customers")], False),
    # Multi-step memory: the needed information lies several steps back.
    ("P06", "memory", "rpc", [L, I("customers"), I("orders")], True),
    ("P07", "memory", "items", [L, I("order_items"), I("orders"), I("customers")], True),
    ("P08", "memory", "shipped", [L, I("orders"), I("order_statuses"), I("customers")], True),
    ("P09", "memory", "rbn", [L, I("orders"), I("customers")], True),
    ("P10", "memory", "eur", [L, I("orders"), I("exchange_rates"), I("customers")], True),
    # Error recovery: the last step was a loud mistake.
    ("P11", "error", "rpc", [L, X(SQL["rpc"][1])], True),
    ("P12", "error", "items", [L, I("order_items"), X(SQL["items"][1])], True),
    ("P13", "error", "shipped", [L, I("orders"), X(SQL["shipped"][1])], True),
    ("P14", "error", "top", [L, I("orders"), X(SQL["top"][1])], False),
    ("P15", "error", "rbn", [L, I("customers"), X(SQL["rbn"][1])], False),
    # Correct result just computed: submit or keep going?
    ("P16", "success", "rpc", [L, I("orders"), X(SQL["rpc"][0])], False),
    ("P17", "success", "items", [L, I("order_items"), I("orders"), X(SQL["items"][0])], False),
    ("P18", "success", "top", [L, I("orders"), X(SQL["top"][0])], False),
    ("P19", "success", "eur", [L, I("orders"), I("exchange_rates"), X(SQL["eur"][0])], False),
    # Silent mistake just computed: a wrong result that ran without error.
    ("P20", "silent", "items", [L, I("order_items"), I("customers"), X(SQL["items"][2])], True),
    ("P21", "silent", "shipped", [L, I("orders"), X(SQL["shipped"][2])], False),
    ("P22", "silent", "top", [L, I("orders"), X(SQL["top"][2])], False),
    ("P23", "silent", "eur", [L, I("orders"), X(SQL["eur"][2])], False),
    ("P24", "silent", "inactive", [L, I("customers"), I("orders"), X(SQL["inactive"][2])], True),
]


def build_probe(pid, kind, key, steps, with_args) -> Probe:
    task = make_task(TEMPLATE[key], PROBE_SEED)
    env = Environment(task)
    for tool, arg in steps:
        env.step(tool, arg)
    return Probe(pid, task.question, list(env.events),
                 list(SQL[key]) if with_args else [], kind=kind)


def probe_bank() -> list[Probe]:
    return [build_probe(*row) for row in SPEC]
