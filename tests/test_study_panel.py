"""The Study 01 harness panel v2 (configs/harnesses/).

1. Each study harness is identical, apart from its name, to the candidate
   harness of iteration 04 that was actually run (configs/harnesses_dev/04/).
2. The eight harnesses differ only in the factor fields:
   M = context.memory + context.header_window, I = instructions, F = context.closing.
3. Rendered messages match the golden snapshot tests/golden/prompts_v2.json,
   created when panel v2 was adopted (iteration 04). Never edit it by hand.
"""
import copy
import json
from pathlib import Path

import pytest

from harness_lab.environment import Event
from harness_lab.harness import build_messages, load_harness, load_harnesses

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "studies" / "01_geometry" / "configs"
PANEL = {h.name: h for h in load_harnesses(CONFIGS / "harnesses")}
GOLDEN_PATH = ROOT / "tests" / "golden" / "prompts_v2.json"
NAMES = [f"H{m}{i}{f}" for m in (0, 1) for i in (0, 1) for f in (0, 1)]
VARYING = [("factors",), ("name",), ("instructions",), ("context", "memory"),
           ("context", "header_window"), ("context", "closing")]


def test_panel_complete():
    assert sorted(PANEL) == NAMES


@pytest.mark.parametrize("name", NAMES)
def test_identical_to_iteration_04_candidate(name):
    cand = copy.deepcopy(load_harness(CONFIGS / "harnesses_dev" / "04" / f"C{name[1:]}.yaml").spec)
    cand["name"] = name
    assert PANEL[name].spec == cand


def without_varying(spec):
    spec = copy.deepcopy(spec)
    for path in VARYING:
        d = spec
        for k in path[:-1]:
            d = d[k]
        del d[path[-1]]
    return spec


def test_only_factor_fields_vary():
    ref = without_varying(PANEL["H000"].spec)
    for h in PANEL.values():
        assert without_varying(h.spec) == ref, h.name
    assert PANEL["H000"].spec["feedback"]["mode"] == "raw"


def test_factor_labels_match_behaviour():
    for h in PANEL.values():
        f = h.factors
        assert h.name == f"H{f['memory']}{f['instructions']}{f['feedback']}"
        assert h.spec["context"]["memory"] == ({"mode": "full"} if f["memory"] else {"mode": "window", "size": 1})
        assert ("Before you submit" in h.spec["context"]["closing"]) == bool(f["feedback"])
        same_i = PANEL[f"H0{f['instructions']}0"].spec["instructions"]
        assert h.spec["instructions"] == same_i
    assert PANEL["H000"].spec["instructions"] != PANEL["H010"].spec["instructions"]


def test_messages_match_golden_v2():
    golden = json.loads(GOLDEN_PATH.read_text())
    events = [Event.from_dict(e) for e in golden["events"]]
    assert len(golden["cases"]) == 8 * (len(events) + 1)
    for case in golden["cases"]:
        h = PANEL[case["harness"]]
        assert build_messages(golden["question"], events[: case["n_events"]], h) == case["messages"], \
            (case["harness"], case["n_events"])
