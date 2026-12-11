"""Spider tasks (iteration 07): real-world text-to-SQL questions as agent tasks.

Spider (Yu et al., 2018; CC BY-SA 4.0) is a public collection of natural-language
questions with gold SQL queries over many small SQLite databases. It is not
redistributed here: `fetch_spider.sh` downloads it to data/external/ and checks
its SHA-256. Only question indices are committed (spider_tasks.json).

Mapping to this study:
- one Spider database = one task family ("template"),
- one Spider question = one task instance; task_id is "<db_id>-<question index>",
  so the existing analysis (families x instances, split-half d_Y^2, family
  bootstrap) applies unchanged.

Grading follows Spider's execution match: the submitted table must equal the gold
result as a multiset of rows (as a list if the gold query sorts at top level), and,
as in Spider, the column order may differ.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import random
import re
import sqlite3
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .environment import MAX_RESULT_ROWS, Environment, Task, tables_match

REPO = Path(__file__).resolve().parents[2]
SPIDER_ROOT = Path(os.environ.get("HARNESS_LAB_SPIDER", REPO / "data" / "external" / "spider_data"))
SPIDER_ZIP_SHA256 = "00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b"

# split name in this study -> (question file, database folder) inside spider_data/
SPLITS = {"pilot": ("train_spider.json", "database"),   # shakedown only, never evidence
          "main": ("test.json", "test_database")}

MAX_PERMUTED_COLUMNS = 6   # column-order matching is tried for up to 6 columns


@dataclass
class SpiderTask(Task):
    db_path: str = ""
    any_column_order: bool = True

    def build_db(self) -> sqlite3.Connection:
        """Exact in-memory copy of the Spider database file (types, keys, views)."""
        mem = sqlite3.connect(":memory:")
        src = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        try:
            src.backup(mem)
        finally:
            src.close()
        return mem


# --- Loading ------------------------------------------------------------------------
@lru_cache(maxsize=None)
def questions(split: str) -> list[dict]:
    qfile, _ = SPLITS[split]
    return json.loads((SPIDER_ROOT / qfile).read_text())


def db_path(split: str, db_id: str) -> Path:
    return SPIDER_ROOT / SPLITS[split][1] / db_id / f"{db_id}.sqlite"


@lru_cache(maxsize=None)
def _schema(path: str) -> dict[str, tuple[list[tuple[str, str]], list]]:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        # Rows are not copied: the database is served from the file (build_db).
        return {n: ([(c[1], c[2]) for c in conn.execute(f'PRAGMA table_info("{n}")')], []) for n in names}
    finally:
        conn.close()


def top_level_order_by(sql: str) -> bool:
    """True if the query sorts its final result (ORDER BY outside any parentheses)."""
    depth, s = 0, re.sub(r"'[^']*'|\"[^\"]*\"", "''", sql.lower())
    for i, ch in enumerate(s):
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and s.startswith("order", i) and re.match(r"order\s+by\b", s[i:]):
            return True
    return False


def make_spider_task(split: str, index: int) -> SpiderTask:
    q = questions(split)[index]
    path = db_path(split, q["db_id"])
    return SpiderTask(
        task_id=f"{q['db_id']}-{index}", template=q["db_id"], seed=index,
        question=q["question"].strip(), tables=_schema(str(path)),
        reference_sql=q["query"].strip().rstrip(";"), ordered=top_level_order_by(q["query"]),
        db_path=str(path))


# --- Grading -------------------------------------------------------------------------
def match_any_column_order(pred: list[tuple], ref: list[tuple], ordered: bool) -> bool:
    if tables_match(pred, ref, ordered):
        return True
    if not pred or not ref or len(pred[0]) != len(ref[0]) or len(ref[0]) > MAX_PERMUTED_COLUMNS:
        return False
    n = len(ref[0])
    return any(tables_match([tuple(r[i] for i in perm) for r in pred], ref, ordered)
               for perm in itertools.permutations(range(n)) if perm != tuple(range(n)))


# --- Eligibility (fixed before any harness is run on Spider) --------------------------
def normalized_sql(sql: str) -> str:
    return re.sub(r"\s+", " ", sql.strip().rstrip(";").lower())


def _reversed_copy(path: str) -> sqlite3.Connection:
    """Same database with every table's rows inserted in reverse order, and with
    SQLite's reverse_unordered_selects on. INTEGER is declared as INT (same integer
    affinity) so that an integer primary key no longer doubles as the rowid: the
    rowids then follow the reversed insertion order, and so do scans and the
    order in which sorting breaks ties (checked in tests/test_spider.py)."""
    src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    mem = sqlite3.connect(":memory:")
    try:
        objs = list(src.execute("SELECT type, name, sql FROM sqlite_master "
                                "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
                                "ORDER BY type = 'table' DESC, rowid"))
        for typ, name, sql in objs:
            if typ == "table":
                sql = re.sub(r"\s+AUTOINCREMENT\b", "", re.sub(r"\bINTEGER\b", "INT", sql, flags=re.I), flags=re.I)
                mem.execute(sql)
                rows = src.execute(f'SELECT * FROM "{name}" ORDER BY rowid DESC').fetchall()
                if rows:
                    mem.executemany(f'INSERT INTO "{name}" VALUES ({", ".join("?" * len(rows[0]))})', rows)
        for typ, name, sql in objs:
            if typ == "view":
                mem.execute(sql)
        mem.commit()
        mem.execute("PRAGMA reverse_unordered_selects = ON")
        return mem
    finally:
        src.close()


def gold_check(split: str, index: int) -> str:
    """'ok' or the reason the question is excluded. Uses no harness and no model."""
    t = make_spider_task(split, index)
    env = Environment(t)
    ev = env.step("execute_sql", t.reference_sql)
    if not ev.ok:
        return "gold_fails_in_environment"          # error, timeout or > MAX_RESULT_ROWS rows
    rows = ev.rows
    if not rows:
        return "gold_result_empty"
    if all(v is None for r in rows for v in r):
        return "gold_result_all_null"
    try:
        alt = _reversed_copy(t.db_path).execute(t.reference_sql).fetchall()
    except sqlite3.Error:
        return "gold_fails_on_reversed_copy"
    if not tables_match(alt, rows, t.ordered):
        return "gold_depends_on_row_order"          # e.g. LIMIT with ties, unordered GROUP BY picks
    env.step("submit_result")
    if not match_any_column_order(env.submitted[1], env.reference_result()[1], t.ordered):
        return "gold_not_self_consistent"
    return "ok"


@lru_cache(maxsize=None)
def eligible(split: str) -> tuple[dict[str, list[int]], dict[str, int]]:
    """Per database: indices of eligible questions, one per distinct gold query
    (Spider often asks the same query twice in different words)."""
    seen, out, reasons = set(), {}, {}
    for i, q in enumerate(questions(split)):
        key = (q["db_id"], normalized_sql(q["query"]))
        if key in seen:
            reasons["duplicate_gold_query"] = reasons.get("duplicate_gold_query", 0) + 1
            continue
        seen.add(key)
        r = gold_check(split, i)
        reasons[r] = reasons.get(r, 0) + 1
        if r == "ok":
            out.setdefault(q["db_id"], []).append(i)
    return out, reasons


def select(split: str, k: int, n_dbs: int | None = None, seed: int = 0) -> list[int]:
    """k eligible questions per database (databases with fewer are dropped), drawn
    at random with a fixed seed. Returned in round-robin order over databases
    (slot 0 of every database, then slot 1, ...), so a run that stops early still
    covers all databases evenly."""
    elig, _ = eligible(split)
    dbs = sorted(d for d, ix in elig.items() if len(ix) >= k)
    if n_dbs is not None:
        dbs = sorted(random.Random(f"{seed}-dbs").sample(dbs, n_dbs))
    picks = {d: sorted(random.Random(f"{seed}-{d}").sample(elig[d], k)) for d in dbs}
    return [picks[d][s] for s in range(k) for d in dbs]


def zip_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


assert MAX_RESULT_ROWS >= 1  # the environment's row limit also bounds gold results
