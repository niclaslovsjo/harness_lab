"""Development harnesses (iteration 03): each differs from its study source
harness in exactly the intended fields."""
from pathlib import Path

import pytest

from harness_lab.environment import Event
from harness_lab.harness import load_harness, load_harnesses, render_user_message

ROOT = Path(__file__).resolve().parents[1] / "studies" / "01_geometry" / "configs"
DEV03 = ROOT / "harnesses_dev" / "03"
NEW_HEADER = "Steps {first}-{last} (earlier steps are hidden):"


def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


@pytest.mark.parametrize("k", [1, 2, 3, 4])
@pytest.mark.parametrize("i,base", [(0, "H000"), (1, "H010")])
def test_dev03_differs_only_in_window(k, i, base):
    dev = flatten(load_harness(DEV03 / f"W{k}-I{i}.yaml").spec)
    src = flatten(load_harness(ROOT / "harnesses_v1" / f"{base}.yaml").spec)
    assert set(dev) == set(src)
    changed = {key for key in dev if dev[key] != src[key]}
    expected = {"name", "context.header_window"} | ({"context.memory.size"} if k != 1 else set())
    assert changed == expected
    assert dev["context.memory.mode"] == "window" and dev["context.memory.size"] == k
    assert dev["context.header_window"] == NEW_HEADER


def test_dev03_complete_set():
    assert sorted(h.name for h in load_harnesses(DEV03)) == sorted(
        f"W{k}-I{i}" for k in (1, 2, 3, 4) for i in (0, 1))


def test_window_rendering():
    h = load_harness(DEV03 / "W2-I0.yaml")
    hist = [Event("list_tables", None, True, "customers\norders"),
            Event("inspect_schema", "customers", True, "id INTEGER, name TEXT"),
            Event("inspect_schema", "orders", True, "id INTEGER, customer_id INTEGER")]
    msg = render_user_message("Q?", hist, h)
    assert "Steps 2-3 (earlier steps are hidden):" in msg
    assert "[2] inspect_schema(customers)" in msg and "[3] inspect_schema(orders)" in msg
    assert "list_tables" not in msg.split("hidden):")[1]


DEV04 = ROOT / "harnesses_dev" / "04"
REMINDER = ("What is the next action? Before you submit, check that your result answers the question: "
            "each column should mean what the question asks for, and joined columns should refer to the same thing.")


@pytest.mark.parametrize("m", [0, 1])
@pytest.mark.parametrize("i", [0, 1])
@pytest.mark.parametrize("f", [0, 1])
def test_dev04_differs_only_in_intended_fields(m, i, f):
    dev = flatten(load_harness(DEV04 / f"C{m}{i}{f}.yaml").spec)
    src = flatten(load_harness(ROOT / "harnesses_v1" / f"H{m}{i}0.yaml").spec)
    assert set(dev) == set(src)
    changed = {key for key in dev if dev[key] != src[key]}
    expected = {"name"} | ({"factors.feedback"} if f else set()) \
        | ({"context.header_window"} if m == 0 else set()) | ({"context.closing"} if f else set())
    assert changed == expected
    assert dev["feedback.mode"] == "raw"
    assert dev["factors.feedback"] == f
    if m == 0:
        assert dev["context.header_window"] == NEW_HEADER and dev["context.memory.size"] == 1
    assert dev["context.closing"] == (REMINDER if f else "What is the next action?")


def test_dev04_complete_set():
    assert sorted(h.name for h in load_harnesses(DEV04)) == [
        f"C{m}{i}{f}" for m in (0, 1) for i in (0, 1) for f in (0, 1)]
