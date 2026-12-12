"""Panel v3 candidates (iteration 08): generated files, and only the five switches vary."""
import sys
from pathlib import Path

import pytest

from harness_lab.harness import load_harness, load_harnesses

STUDY = Path(__file__).parents[1] / "studies" / "01_geometry"
sys.path.insert(0, str(STUDY))
import make_panel_v3 as mp  # noqa: E402

CAND = STUDY / "configs" / "harnesses_v3_candidates"


def test_files_are_exactly_the_generator_output():
    files = sorted(CAND.glob("*.yaml"))
    assert len(files) == 32
    gen = mp.candidates()
    for f in files:
        assert f.read_text() == mp.render(gen[f.stem]), f.name


def flat(d, prefix=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def test_only_the_switch_fields_vary_and_memory_is_full():
    hs = load_harnesses(CAND)
    base = flat(load_harness(STUDY / "configs/harnesses/H111.yaml").spec)
    allowed = {"name", "instructions", "context.closing", "feedback.mode", "protocol"}
    for h in hs:
        f = flat(h.spec)
        assert h.spec["context"]["memory"] == {"mode": "full"}
        assert h.factors["memory"] == 1
        diff = {k for k in base if not k.startswith("factors.") and f.get(k) != base[k]}
        assert diff <= allowed, (h.name, diff)
        bits = h.name[1:]
        assert [h.factors[s] for s in mp.SWITCHES] == [int(c) for c in bits]
        assert (mp.EXAMPLE in h.spec["instructions"]) == (bits[3] == "1")
        assert (h.spec["protocol"] == mp.PROTOCOL_W1) == (bits[4] == "1")
        assert h.spec["feedback"]["mode"] == ("structured" if bits[2] == "1" else "raw")


@pytest.mark.parametrize("name", ["V00000", "V11111"])
def test_reply_format_is_unchanged(name):
    """The paraphrase keeps the exact reply format the parser relies on."""
    p = load_harness(CAND / f"{name}.yaml").spec["protocol"]
    for s in ('"Action: <number>"', '"Table: <table name>"', '"SQL: <one SQL query on a single line>"'):
        assert s in p


def test_selection_finds_the_non_additive_harnesses():
    """Synthetic fingerprints: distances additive in the switches, except that three
    harnesses behave idiosyncratically. The rule must pick a set that includes them
    (low agreement) and respect the balance constraint."""
    import itertools
    import numpy as np
    import select_panel_v3 as sp
    F = np.array(list(itertools.product((0, 1), repeat=5)))
    names = ["V" + "".join(map(str, f)) for f in F]
    rng = np.random.default_rng(3)
    pos = F * np.array([1.0, 0.8, 0.6, 0.4, 0.2])
    odd = [5, 18, 27]
    pos = np.hstack([pos, np.zeros((32, 1))])
    pos[odd, -1] = 3.0 + rng.random(3)
    dm = np.linalg.norm(pos[:, None] - pos[None], axis=2)
    chosen, score = sp.select(dm, F, names, n_random=300)
    assert sp.admissible(chosen, F)
    assert len(set(chosen) & set(odd)) >= 1
    rnd = [sp.agreement(sorted(rng.choice(32, 8, replace=False)), dm, F) for _ in range(50)]
    assert score < np.median(rnd)
