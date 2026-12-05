"""Behavioral probes: replay a shared raw history into a harness and measure."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .environment import TOOLS, Event
from .harness import Harness, action_prompt, argument_prompt
from .model import LocalModel


@dataclass
class Probe:
    probe_id: str
    question: str
    history: list[Event]
    sql_candidates: list[str] = field(default_factory=list)  # empty = tool-level only
    kind: str = ""

    def to_dict(self):
        return {"probe_id": self.probe_id, "kind": self.kind, "question": self.question,
                "history": [e.to_dict() for e in self.history],
                "sql_candidates": self.sql_candidates}


def measure(model: LocalModel, h: Harness, probe: Probe) -> dict:
    prompt = action_prompt(model.tokenizer, probe.question, probe.history, h)
    tool = model.action_distribution(prompt, [h.codes[t] for t in TOOLS])
    record = {"probe_id": probe.probe_id, "harness": h.name, "harness_sha256": h.sha256,
              "tools": list(TOOLS),
              "tool": tool, "prompt": prompt}
    if probe.sql_candidates:
        prefix = argument_prompt(prompt, "execute_sql", h)
        scores = [model.score_continuation(prefix, " " + sql + model.eos_text)
                  for sql in probe.sql_candidates]
        lp = np.array([s["logprob"] for s in scores])
        dist = np.exp(lp - lp.max()); dist /= dist.sum()
        norm = np.array([s["logprob"] / s["n_tokens"] for s in scores])
        record["args"] = {"candidates": probe.sql_candidates, "scores": scores,
                          "probs": dist.tolist(), "length_normalized_logprob": norm.tolist()}
    return record


# --- Geometry -----------------------------------------------------------------------
def fingerprint(dists: np.ndarray) -> np.ndarray:
    """dists: (J, K) rows summing to one -> vec(sqrt(P)) / sqrt(J)."""
    dists = np.asarray(dists, dtype=float)
    return np.sqrt(dists).ravel() / np.sqrt(dists.shape[0])


def hellinger_distance(z_a: np.ndarray, z_b: np.ndarray) -> float:
    return float(np.linalg.norm(z_a - z_b) / np.sqrt(2))
