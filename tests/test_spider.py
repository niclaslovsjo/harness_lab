"""Spider adapter (iteration 07): checks that need no model.

The tests that read Spider itself are skipped when the dataset has not been
downloaded (studies/01_geometry/fetch_spider.sh).
"""
import os
import sqlite3

import pytest

from harness_lab import spider as s
from harness_lab.environment import Environment, evaluate

HAVE = (s.SPIDER_ROOT / "test.json").exists()
needs_data = pytest.mark.skipif(not HAVE, reason="Spider not downloaded")


# --- Pure functions ------------------------------------------------------------------
@pytest.mark.parametrize("sql, expected", [
    ("SELECT a FROM t ORDER BY a", True),
    ("SELECT a FROM t order  by a DESC LIMIT 1", True),
    ("SELECT a FROM t WHERE a IN (SELECT b FROM u ORDER BY b LIMIT 3)", False),
    ("SELECT a FROM t WHERE name = 'order by x'", False),
    ("SELECT a FROM t", False),
    ("SELECT a FROM (SELECT a FROM t ORDER BY a) ORDER BY a", True),
])
def test_top_level_order_by(sql, expected):
    assert s.top_level_order_by(sql) is expected


def test_match_any_column_order():
    ref = [(1, "a"), (2, "b")]
    assert s.match_any_column_order([("a", 1), ("b", 2)], ref, ordered=False)
    assert s.match_any_column_order([("b", 2), ("a", 1)], ref, ordered=False)
    assert not s.match_any_column_order([("b", 2), ("a", 1)], ref, ordered=True)
    assert not s.match_any_column_order([("a", 1)], ref, ordered=False)
    assert not s.match_any_column_order([("a", 1, 0), ("b", 2, 0)], ref, ordered=False)
    assert not s.match_any_column_order([("a", 2), ("b", 1)], ref, ordered=False)
    assert not s.match_any_column_order([], ref, ordered=False)


def test_normalized_sql_dedups_whitespace_and_case():
    assert s.normalized_sql("SELECT  a\nFROM t;") == s.normalized_sql("select a from t")


@pytest.fixture
def tiny_db(tmp_path):
    p = tmp_path / "tiny.sqlite"
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE emp (id INTEGER PRIMARY KEY, name TEXT, salary INTEGER)")
    c.executemany("INSERT INTO emp VALUES (?, ?, ?)", [(1, "A", 10), (2, "B", 30), (3, "C", 30)])
    c.execute("CREATE VIEW rich AS SELECT name FROM emp WHERE salary > 20")
    c.commit()
    c.close()
    return p


def test_reversed_copy_keeps_content_and_flags_ties(tiny_db):
    rev = s._reversed_copy(str(tiny_db))
    assert sorted(rev.execute("SELECT * FROM emp").fetchall()) == [(1, "A", 10), (2, "B", 30), (3, "C", 30)]
    assert sorted(rev.execute("SELECT * FROM rich").fetchall()) == [("B",), ("C",)]
    orig = sqlite3.connect(tiny_db)
    tie = "SELECT name FROM emp ORDER BY salary DESC LIMIT 1"   # B and C tie
    assert orig.execute(tie).fetchall() != rev.execute(tie).fetchall()


def test_spider_task_serves_the_file_read_only(tiny_db):
    t = s.SpiderTask(task_id="tiny-0", template="tiny", seed=0, question="q",
                     tables=s._schema(str(tiny_db)), reference_sql="SELECT name, salary FROM emp",
                     db_path=str(tiny_db))
    env = Environment(t)
    assert env.step("list_tables").observation == "emp"
    assert env.step("inspect_schema", "emp").observation == "id INTEGER, name TEXT, salary INTEGER"
    assert not env.step("execute_sql", "DELETE FROM emp").ok
    assert env.step("execute_sql", "SELECT salary, name FROM emp").ok      # columns swapped
    env.step("submit_result")
    assert evaluate(env)
    assert sqlite3.connect(tiny_db).execute("SELECT COUNT(*) FROM emp").fetchone()[0] == 3


def test_column_order_relaxation_is_spider_only(tiny_db):
    """Our own templates keep strict column order."""
    from harness_lab.environment import make_task
    t = make_task("revenue_per_customer", 1001)
    env = Environment(t)
    env.step("execute_sql", "SELECT SUM(amount), customer_id FROM orders GROUP BY customer_id")
    env.step("submit_result")
    assert not evaluate(env)


# --- On the real dataset ---------------------------------------------------------------
@needs_data
def test_dataset_is_the_pinned_version():
    z = s.SPIDER_ROOT.parent / "spider_data.zip"
    if not z.exists():
        pytest.skip("zip removed after extraction")
    assert s.zip_sha256(z) == s.SPIDER_ZIP_SHA256


@needs_data
def test_task_ids_parse_as_family_and_instance():
    t = s.make_spider_task("main", 5)
    fam, inst = t.task_id.rsplit("-", 1)
    assert fam == t.template == s.questions("main")[5]["db_id"] and int(inst) == 5


@needs_data
@pytest.mark.parametrize("index", [0, 5, 100, 500, 1000, 2000])
def test_gold_answer_is_graded_correct_and_a_wrong_one_is_not(index):
    t = s.make_spider_task("main", index)
    if s.gold_check("main", index) != "ok":
        pytest.skip("question not eligible")
    env = Environment(t)
    assert env.step("execute_sql", t.reference_sql).ok
    env.step("submit_result")
    assert evaluate(env)
    env2 = Environment(t)
    table = next(iter(t.tables))
    env2.step("execute_sql", f'SELECT COUNT(*) + 987654 FROM "{table}"')
    env2.step("submit_result")
    assert not evaluate(env2)


@needs_data
@pytest.mark.skipif(not os.environ.get("HARNESS_LAB_SLOW"), reason="slow (minutes): set HARNESS_LAB_SLOW=1")
def test_frozen_selection_matches_the_rules():
    """spider_tasks.json must be exactly what select() produces from the pinned data."""
    import json
    from pathlib import Path
    f = Path(__file__).parents[1] / "studies" / "01_geometry" / "spider_tasks.json"
    if not f.exists():
        pytest.skip("selection not yet written")
    sel = json.loads(f.read_text())
    for split in ("pilot", "main"):
        spec = sel[split]
        assert s.select(split, spec["k"], spec.get("n_dbs"), spec["seed"]) == spec["indices"]
