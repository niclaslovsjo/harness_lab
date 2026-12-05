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


TEMPLATES = {"revenue_per_customer": revenue_per_customer}


def make_task(template: str, seed: int) -> Task:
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
    return tables_match(env.submitted[1], ref_rows, env.task.ordered)
