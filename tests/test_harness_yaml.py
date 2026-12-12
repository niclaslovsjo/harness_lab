"""The YAML files are the complete definition of each harness.

These tests check three things:
1. The YAML-based interpreter produces exactly the same texts as the original
   Python implementation did (golden snapshot taken before the refactor).
2. The eight Study 01 harnesses differ only in the three factor fields.
3. Malformed YAML files are rejected instead of silently falling back.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from harness_lab.environment import Environment, Event, make_task
from harness_lab.harness import (HarnessSpecError, _validate, action_prompt, argument_prompt,
                                 build_messages, load_harness, load_harnesses, render_error,
                                 render_user_message)

ROOT = Path(__file__).resolve().parents[1]
HARNESS_DIR = ROOT / "studies" / "01_geometry" / "configs" / "harnesses_v1"
GOLDEN = json.loads((ROOT / "tests" / "golden" / "prompts_pre_yaml.json").read_text())
MODEL = json.loads((ROOT / "studies" / "01_geometry" / "configs" / "model.json").read_text())

HARNESSES = {h.name: h for h in load_harnesses(HARNESS_DIR)}
EVENTS = [Event.from_dict(e) for e in GOLDEN["events"]]


@pytest.fixture(scope="module")
def tokenizer():
    transformers = pytest.importorskip("transformers")
    try:
        return transformers.AutoTokenizer.from_pretrained(
            MODEL["repo"], revision=MODEL["revision"], local_files_only=True)
    except OSError:
        pytest.skip("tokenizer not in local Hugging Face cache")


# --- 1. Identical texts ------------------------------------------------------------
def test_golden_covers_all_harnesses_and_history_lengths():
    assert sorted(HARNESSES) == [f"H{i:03b}" for i in range(8)]
    assert len(GOLDEN["cases"]) == 8 * (len(EVENTS) + 1)


@pytest.mark.parametrize("case", GOLDEN["cases"], ids=lambda c: f"{c['harness']}-n{c['n_events']}")
def test_messages_identical_to_pre_yaml(case):
    h = HARNESSES[case["harness"]]
    assert build_messages(GOLDEN["question"], EVENTS[: case["n_events"]], h) == case["messages"]


def test_full_prompts_identical_to_pre_yaml(tokenizer):
    for case in GOLDEN["cases"]:
        h = HARNESSES[case["harness"]]
        prompt = action_prompt(tokenizer, GOLDEN["question"], EVENTS[: case["n_events"]], h)
        assert prompt == case["action_prompt"], (case["harness"], case["n_events"])
        for tool, expected in case["argument_prompts"].items():
            assert argument_prompt(prompt, tool, h) == expected


def test_structured_errors_identical_to_pre_yaml():
    h = HARNESSES["H001"]
    for raw, expected in GOLDEN["structured_errors"].items():
        assert render_error(raw, h) == expected


# --- 2. Only the factors vary ------------------------------------------------------
VARYING = [("factors",), ("name",), ("instructions",), ("context", "memory"), ("feedback", "mode")]


def without_varying(spec):
    spec = copy.deepcopy(spec)
    for path in VARYING:
        d = spec
        for k in path[:-1]:
            d = d[k]
        del d[path[-1]]
    return spec


def test_fixed_fields_identical_across_harnesses():
    reference = without_varying(HARNESSES["H000"].spec)
    for h in HARNESSES.values():
        assert without_varying(h.spec) == reference, h.name


def test_factor_labels_match_behaviour():
    for h in HARNESSES.values():
        f = h.factors
        assert h.name == f"H{f['memory']}{f['instructions']}{f['feedback']}"
        assert h.spec["context"]["memory"] == ({"mode": "full"} if f["memory"] else {"mode": "window", "size": 1})
        assert h.spec["feedback"]["mode"] == ("structured" if f["feedback"] else "raw")
    assert HARNESSES["H010"].spec["instructions"] == HARNESSES["H111"].spec["instructions"]
    assert HARNESSES["H000"].spec["instructions"] != HARNESSES["H010"].spec["instructions"]


def test_hashes_distinct_and_stable():
    hashes = {h.sha256 for h in HARNESSES.values()}
    assert len(hashes) == 8
    assert load_harness(HARNESS_DIR / "H101.yaml").sha256 == HARNESSES["H101"].sha256


# --- 3. Validation ----------------------------------------------------------------------
@pytest.mark.parametrize("mutate", [
    lambda s: s.pop("instructions"),
    lambda s: s.update(extra_key=1),
    lambda s: s["context"]["memory"].update(mode="sometimes"),
    lambda s: s["context"]["memory"].update(size=0),
    lambda s: s["feedback"].update(mode="verbose"),
    lambda s: s["feedback"]["rules"].append({"pattern": "(", "category": "X", "hint": ""}),
    lambda s: s["action_protocol"]["codes"].update(execute_sql="1"),
], ids=["missing", "unknown", "memory-mode", "window-size", "feedback-mode", "bad-regex", "duplicate-code"])
def test_invalid_specs_rejected(mutate):
    spec = copy.deepcopy(HARNESSES["H000"].spec)
    mutate(spec)
    with pytest.raises((HarnessSpecError, re.error)):
        _validate(spec)


# --- Behaviour of the memory window ------------------------------------------------------
def test_window_memory_shows_only_last_steps():
    task = make_task("revenue_per_customer", 1)
    env = Environment(task)
    env.step("list_tables"); env.step("inspect_schema", "orders")
    full = render_user_message(task.question, env.events, HARNESSES["H100"])
    last = render_user_message(task.question, env.events, HARNESSES["H000"])
    assert "list_tables()" in full and "list_tables()" not in last
    assert "[2] inspect_schema(orders)" in last


def test_window_size_is_configurable():
    spec = copy.deepcopy(HARNESSES["H000"].spec)
    spec["context"]["memory"] = {"mode": "window", "size": 2}
    spec["context"]["header_window"] = "Most recent steps (steps {first}-{last}):"
    _validate(spec)
    from harness_lab.harness import Harness
    h = Harness(spec, "test", "inline")
    text = render_user_message("Q", EVENTS[:5], h)
    assert "steps 4-5" in text and "[4]" in text and "[5]" in text and "[3]" not in text


# --- Factor labels (panel v3 adds more switches) -------------------------------------
def test_factor_labels_are_validated(tmp_path):
    import yaml as _yaml
    from harness_lab.harness import HarnessSpecError, load_harness
    src = Path(__file__).parents[1] / "studies/01_geometry/configs/harnesses/H111.yaml"
    spec = _yaml.safe_load(src.read_text())
    spec["factors"]["example"] = 1                     # extra switches are allowed
    (tmp_path / "H111.yaml").write_text(_yaml.safe_dump(spec))
    assert load_harness(tmp_path / "H111.yaml").factors["example"] == 1
    for bad in ({"instructions": 1}, {"memory": 2}, {"memory": "1"}):
        spec["factors"] = bad
        (tmp_path / "H111.yaml").write_text(_yaml.safe_dump(spec))
        with pytest.raises(HarnessSpecError):
            load_harness(tmp_path / "H111.yaml")
