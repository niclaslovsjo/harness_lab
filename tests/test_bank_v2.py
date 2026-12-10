"""Bank v2 (protocol P11): built by a fixed rule from development episodes only."""
import importlib.util
from pathlib import Path

import numpy as np

from harness_lab.environment import Environment, make_task
from harness_lab.heldout import HELDOUT_TEMPLATES

STUDY = Path(__file__).resolve().parents[1] / "studies" / "01_geometry"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, STUDY / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bank_v2 = _load("bank_v2")


def test_bank_v2_is_deterministic_and_sized():
    a, b = bank_v2.bank_v2(), bank_v2.bank_v2()
    assert [p.to_dict() for p in a] == [p.to_dict() for p in b]
    assert len(a) == 30
    assert sum(bool(p.sql_candidates) for p in a) == 14
    assert all(2 <= len(p.sql_candidates) <= 4 for p in a if p.sql_candidates)


def test_bank_v2_uses_development_templates_only():
    for s in bank_v2.divergence_states(bank_v2.load_calibration_episodes()):
        assert s["template"] not in HELDOUT_TEMPLATES
        assert 1000 <= s["seed"] < 9000


def test_every_state_is_a_real_divergence():
    for s in bank_v2.divergence_states(bank_v2.load_calibration_episodes()):
        assert len(s["next_actions"]) >= 2


def test_histories_replay_exactly_in_the_environment():
    for s in bank_v2.divergence_states(bank_v2.load_calibration_episodes()):
        env = Environment(make_task(s["template"], s["seed"]))
        for ev in s["history"]:
            env.step(ev["tool"], ev["arg"])
        assert [e.to_dict() for e in env.events] == s["history"]


def test_ragged_fingerprint_equals_mean_hellinger(tmp_path):
    analyze_v2 = _load("analyze_bank_v2")
    import json
    rows = [("A", "V1", [1.0, 0, 0, 0], [0.5, 0.5]), ("B", "V1", [0, 1.0, 0, 0], [1.0, 0.0]),
            ("A", "V2", [0.5, 0.5, 0, 0], [0.2, 0.3, 0.5]), ("B", "V2", [0.5, 0.5, 0, 0], [0.2, 0.3, 0.5])]
    with open(tmp_path / "measurements.jsonl", "w") as f:
        for h, p, t, ar in rows:
            f.write(json.dumps({"harness": h, "probe_id": p, "tool": {"probs": t},
                                "args": {"probs": ar}}) + "\n")
    T, A, _, _ = analyze_v2.ragged_fingerprints(tmp_path, ["A", "B"])
    d_tool = np.linalg.norm(T[0] - T[1]) / np.sqrt(2)
    # probe V1 has Hellinger 1, V2 has 0: mean squared = 0.5
    assert np.isclose(d_tool**2, 0.5)
    h1 = 0.5 * np.sum((np.sqrt([0.5, 0.5]) - np.sqrt([1.0, 0.0]))**2)
    assert np.isclose((np.linalg.norm(A[0] - A[1]) / np.sqrt(2))**2, h1 / 2)
