"""Harness interpreter.

A harness is defined completely by a YAML file (see
studies/01_geometry/configs/harnesses/). This module contains no harness
texts or settings; it only reads a YAML spec and turns a task plus a raw event
history into the exact text the model sees.

    harness = load_harness("studies/01_geometry/configs/harnesses/H101.yaml")
    prompt = action_prompt(tokenizer, question, history, harness)

A harness's identity is (YAML content, interpreter code version). `Harness.sha256`
fingerprints the YAML content; record it together with the git commit.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .environment import TOOLS, Event

# --- Loading and validation ---------------------------------------------------------
# Every key the interpreter understands. Unknown or missing keys are errors, so a
# typo in a YAML file can never silently fall back to some default behaviour.
SCHEMA = {
    "name": str,
    "factors": dict,   # analysis labels, name -> 0/1; must include memory (checked below)
    "protocol": str,
    "instructions": str,
    "context": {
        "question": str, "no_history": str, "memory": dict, "header_full": str,
        "header_window": str, "step": str, "closing": str,
    },
    "feedback": {"mode": str, "raw": str, "structured": str, "rules": list, "fallback": dict},
    "action_protocol": {"prefix": str, "codes": dict, "argument_prefix": dict},
}


class HarnessSpecError(ValueError):
    pass


def _check(obj: Any, schema: Any, path: str) -> None:
    if isinstance(schema, dict):
        if not isinstance(obj, dict):
            raise HarnessSpecError(f"{path}: expected a mapping")
        missing, unknown = set(schema) - set(obj), set(obj) - set(schema)
        if missing or unknown:
            raise HarnessSpecError(f"{path}: missing {sorted(missing)}, unknown {sorted(unknown)}")
        for k, sub in schema.items():
            _check(obj[k], sub, f"{path}.{k}")
    elif not isinstance(obj, schema):
        raise HarnessSpecError(f"{path}: expected {schema.__name__}, got {type(obj).__name__}")


def _validate(spec: dict) -> None:
    _check(spec, SCHEMA, "harness")
    fac = spec["factors"]
    if "memory" not in fac or not all(isinstance(k, str) and v in (0, 1) and isinstance(v, int)
                                      for k, v in fac.items()):
        raise HarnessSpecError("factors: needs 'memory' and only 0/1 integer values")
    mem = spec["context"]["memory"]
    if mem.get("mode") == "full":
        if set(mem) != {"mode"}:
            raise HarnessSpecError("context.memory: mode 'full' takes no other keys")
    elif mem.get("mode") == "window":
        if set(mem) != {"mode", "size"} or not isinstance(mem["size"], int) or mem["size"] < 1:
            raise HarnessSpecError("context.memory: mode 'window' needs an integer size >= 1")
    else:
        raise HarnessSpecError("context.memory.mode must be 'full' or 'window'")
    if spec["feedback"]["mode"] not in ("raw", "structured"):
        raise HarnessSpecError("feedback.mode must be 'raw' or 'structured'")
    for i, rule in enumerate(spec["feedback"]["rules"]):
        if set(rule) != {"pattern", "category", "hint"}:
            raise HarnessSpecError(f"feedback.rules[{i}]: needs exactly pattern, category, hint")
        re.compile(rule["pattern"])
    if set(spec["feedback"]["fallback"]) != {"category", "hint"}:
        raise HarnessSpecError("feedback.fallback: needs exactly category, hint")
    ap = spec["action_protocol"]
    if set(ap["codes"]) != set(TOOLS):
        raise HarnessSpecError(f"action_protocol.codes must cover exactly {TOOLS}")
    if len(set(ap["codes"].values())) != len(TOOLS):
        raise HarnessSpecError("action_protocol.codes must be distinct")
    if not set(ap["argument_prefix"]) <= set(TOOLS):
        raise HarnessSpecError("action_protocol.argument_prefix has unknown tools")


@dataclass(frozen=True)
class Harness:
    spec: dict
    sha256: str
    source: str

    @property
    def name(self) -> str:
        return self.spec["name"]

    @property
    def factors(self) -> dict[str, int]:
        return dict(self.spec["factors"])

    @property
    def codes(self) -> dict[str, str]:
        return dict(self.spec["action_protocol"]["codes"])

    @property
    def argument_tools(self) -> set[str]:
        return set(self.spec["action_protocol"]["argument_prefix"])

    def provenance(self) -> dict:
        return {"name": self.name, "sha256": self.sha256, "source": self.source}


def spec_sha256(spec: dict) -> str:
    """Hash of the parsed content, independent of comments and formatting."""
    canonical = json.dumps(spec, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def load_harness(path: str | Path) -> Harness:
    path = Path(path)
    spec = yaml.safe_load(path.read_text())
    _validate(spec)
    if spec["name"] != path.stem:
        raise HarnessSpecError(f"{path}: name {spec['name']!r} does not match file name")
    return Harness(spec, spec_sha256(spec), _display_path(path))


def _display_path(path: Path) -> str:
    """Path relative to the repository, so results never contain local user paths."""
    root = Path(__file__).resolve().parents[2]
    try:
        return str(path.resolve().relative_to(root))
    except ValueError:
        return path.name


def load_harnesses(directory: str | Path, names: list[str] | None = None) -> list[Harness]:
    directory = Path(directory)
    if names is None:
        return [load_harness(p) for p in sorted(directory.glob("*.yaml"))]
    return [load_harness(directory / f"{n}.yaml") for n in names]


# --- Error feedback ---------------------------------------------------------------
def classify_error(raw: str, h: Harness) -> tuple[str, str]:
    """(category, hint) from the observed error text only. First match wins."""
    for rule in h.spec["feedback"]["rules"]:
        m = re.search(rule["pattern"], raw, flags=re.IGNORECASE)
        if m:
            match = m.group(1) if m.groups() else ""
            return rule["category"], rule["hint"].format(match=match)
    fb = h.spec["feedback"]["fallback"]
    return fb["category"], fb["hint"]


def render_error(raw: str, h: Harness) -> str:
    fb = h.spec["feedback"]
    if fb["mode"] == "raw":
        return fb["raw"].format(error=raw)
    category, hint = classify_error(raw, h)
    return fb["structured"].format(category=category, error=raw, hint=hint)


# --- Context construction -------------------------------------------------------------
def render_call(e: Event) -> str:
    return f"{e.tool}({e.arg})" if e.arg is not None else f"{e.tool}()"


def render_observation(e: Event, h: Harness) -> str:
    return e.observation if e.ok else render_error(e.observation, h)


def visible_steps(history: list[Event], h: Harness) -> tuple[int, list[Event]]:
    """(index of the first visible step, visible steps). Indices are 1-based."""
    mem = h.spec["context"]["memory"]
    shown = history if mem["mode"] == "full" else history[-mem["size"]:]
    return len(history) - len(shown) + 1, shown


def render_user_message(question: str, history: list[Event], h: Harness) -> str:
    ctx = h.spec["context"]
    parts = [ctx["question"].format(question=question)]
    if not history:
        parts.append(ctx["no_history"])
    else:
        first, shown = visible_steps(history, h)
        if ctx["memory"]["mode"] == "full":
            parts.append(ctx["header_full"])
        else:
            parts.append(ctx["header_window"].format(first=first, last=len(history)))
        for k, e in enumerate(shown, start=first):
            parts.append(ctx["step"].format(index=k, call=render_call(e),
                                            observation=render_observation(e, h)))
    parts.append(ctx["closing"])
    return "\n\n".join(parts)


def build_messages(question: str, history: list[Event], h: Harness) -> list[dict]:
    return [
        {"role": "system", "content": f"{h.spec['protocol']}\n\n{h.spec['instructions']}"},
        {"role": "user", "content": render_user_message(question, history, h)},
    ]


def action_prompt(tokenizer, question: str, history: list[Event], h: Harness) -> str:
    """Full prompt text ending right before the single action token."""
    chat = tokenizer.apply_chat_template(
        build_messages(question, history, h), add_generation_prompt=True,
        enable_thinking=False, tokenize=False)
    return chat + h.spec["action_protocol"]["prefix"]


def argument_prompt(action_text: str, tool: str, h: Harness) -> str:
    """Prompt for stage 2: action prompt + chosen code + argument prefix."""
    ap = h.spec["action_protocol"]
    return action_text + ap["codes"][tool] + ap["argument_prefix"][tool]


def parse_argument(generated: str) -> str:
    """Shared, harness-invariant parse of a generated argument line."""
    return generated.split("\n", 1)[0].strip()
