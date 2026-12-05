"""The probe bank: histories are what they claim to be, candidates behave as labelled."""
import pytest

from harness_lab.environment import TOOLS, Environment, evaluate, make_task
from harness_lab.harness import load_harnesses
from harness_lab.probe_bank import PROBE_SEED, SPEC, SQL, TEMPLATE, probe_bank
from pathlib import Path

BANK = probe_bank()
PANEL = load_harnesses(Path(__file__).resolve().parents[1] / "studies" / "01_geometry" / "configs" / "harnesses")


def test_size_and_kinds():
    assert len(BANK) == 24 and len({p.probe_id for p in BANK}) == 24
    assert sum(bool(p.sql_candidates) for p in BANK) == 12
    kinds = [p.kind for p in BANK]
    assert {k: kinds.count(k) for k in set(kinds)} == {"discovery": 5, "memory": 5, "error": 5,
                                                       "success": 4, "silent": 5}
    assert PROBE_SEED >= 1000 and PROBE_SEED < 9000


def submit(key, sql):
    env = Environment(make_task(TEMPLATE[key], PROBE_SEED))
    ev = env.step("execute_sql", sql)
    if ev.ok:
        env.step("submit_result")
    return ev.ok, ev.ok and evaluate(env)


@pytest.mark.parametrize("key", sorted(SQL))
def test_candidates_are_correct_loud_silent(key):
    correct, loud, silent = SQL[key]
    assert submit(key, correct) == (True, True)
    assert submit(key, loud)[0] is False
    assert submit(key, silent) == (True, False)


@pytest.mark.parametrize("probe", BANK, ids=lambda p: p.probe_id)
def test_history_matches_kind(probe):
    h = probe.history
    assert all(e.tool in TOOLS for e in h) and not any(e.tool == "submit_result" for e in h)
    if probe.kind == "error":
        assert not h[-1].ok
    else:
        assert all(e.ok for e in h)
    if probe.kind in ("success", "silent"):
        assert h[-1].tool == "execute_sql"
        env = Environment(make_task(TEMPLATE[next(r[2] for r in SPEC if r[0] == probe.probe_id)], PROBE_SEED))
        env.step("execute_sql", h[-1].arg); env.step("submit_result")
        assert evaluate(env) == (probe.kind == "success")


def test_probes_render_under_every_panel_harness():
    from harness_lab.harness import build_messages
    for p in BANK:
        texts = {str(build_messages(p.question, p.history, h)) for h in PANEL}
        # With an empty history the memory setting cannot matter (P01): 4 renderings.
        assert len(texts) == (4 if not p.history else 8), p.probe_id
