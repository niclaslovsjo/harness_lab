"""Full episodes with the two-stage action protocol."""
from __future__ import annotations

import time

import numpy as np

from .environment import TOOLS, Environment, Task, evaluate
from .harness import Harness, action_prompt, argument_prompt, parse_argument
from .model import LocalModel

MAX_TOOL_CALLS = 12


def run_episode(model: LocalModel, h: Harness, task: Task, seed: int) -> dict:
    env = Environment(task)
    rng = np.random.default_rng(seed)
    steps = []
    t0 = time.monotonic()
    usage0 = model.usage.as_dict()
    for step in range(MAX_TOOL_CALLS):
        prompt = action_prompt(model.tokenizer, task.question, env.events, h)
        dist = model.action_distribution(prompt, [h.codes[t] for t in TOOLS])
        tool = TOOLS[int(rng.choice(len(TOOLS), p=dist["probs"]))]
        rec = {"step": step, "tool_probs": dist["probs"], "tool": tool}
        arg = None
        if tool in h.argument_tools:
            gen = model.generate_argument(argument_prompt(prompt, tool, h),
                                          seed=int(rng.integers(2**31)))
            arg = parse_argument(gen["text"])
            rec["generated"] = gen
        event = env.step(tool, arg)
        rec["event"] = event.to_dict()
        steps.append(rec)
        if env.done:
            break
    usage1 = model.usage.as_dict()
    return {
        "task_id": task.task_id, "harness": h.name, "harness_sha256": h.sha256, "seed": seed,
        "success": evaluate(env), "submitted": env.submitted is not None,
        "n_steps": len(steps), "budget_exhausted": not env.done,
        "wall_s": time.monotonic() - t0,
        "usage": {k: usage1[k] - usage0[k] for k in usage1},
        "steps": steps,
    }
