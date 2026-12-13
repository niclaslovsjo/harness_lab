"""Local inference with MLX: action logits, teacher-forced scoring, generation."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler


@dataclass(frozen=True)
class ModelConfig:
    repo: str
    revision: str
    action_temperature: float = 1.0
    argument_temperature: float = 1.0
    max_argument_tokens: int = 128

    @classmethod
    def from_json(cls, path: str | Path) -> "ModelConfig":
        return cls(**json.loads(Path(path).read_text()))


@dataclass
class Usage:
    forward_passes: int = 0
    input_tokens: int = 0
    generated_tokens: int = 0
    scored_tokens: int = 0

    def as_dict(self):
        return dict(self.__dict__)


# MLX keeps freed GPU buffers in a cache for reuse. Without a limit that cache grew to
# ~9.8 GB while probing (active memory ~3.2 GB), enough to exhaust a 16 GB machine.
# The limit and the per-call clear only change memory reuse, never the computed values.
CACHE_LIMIT_BYTES = 1 << 30


class TokenBoundaryError(RuntimeError):
    pass


class LocalModel:
    def __init__(self, cfg: ModelConfig):
        self.cfg = cfg
        self.model, self.tokenizer = load(cfg.repo, revision=cfg.revision)
        self.eos_text = self.tokenizer.eos_token          # "<|im_end|>" for Qwen3
        self.eos_id = self.tokenizer.eos_token_id
        self.usage = Usage()
        mx.set_cache_limit(CACHE_LIMIT_BYTES)

    @staticmethod
    def memory_stats() -> dict:
        """Current MLX memory use in bytes (for logging during long runs)."""
        return {"active": mx.get_active_memory(), "cache": mx.get_cache_memory(),
                "peak": mx.get_peak_memory()}

    def encode(self, text: str) -> list[int]:
        return self.tokenizer.encode(text, add_special_tokens=False)

    def _split(self, prefix: str, continuation: str) -> tuple[list[int], list[int]]:
        """Tokenize prefix+continuation and verify the prefix tokens are unchanged."""
        pre = self.encode(prefix)
        full = self.encode(prefix + continuation)
        if full[: len(pre)] != pre:
            raise TokenBoundaryError(f"continuation {continuation[:30]!r} merges with prefix")
        return pre, full[len(pre):]

    def _last_logits(self, ids: list[int]) -> np.ndarray:
        logits = self.model(mx.array([ids]))[0, -1].astype(mx.float32)
        self.usage.forward_passes += 1
        self.usage.input_tokens += len(ids)
        out = np.array(logits, dtype=np.float64)
        mx.clear_cache()
        return out

    # Stage 1: tool choice ----------------------------------------------------------
    def action_distribution(self, prompt: str, codes: list[str]) -> dict:
        """Exact distribution over single-token action codes at the next position."""
        ids = self.encode(prompt)
        code_ids = []
        for c in codes:
            pre, cont = self._split(prompt, c)
            if len(cont) != 1:
                raise TokenBoundaryError(f"action code {c!r} is {len(cont)} tokens in context")
            code_ids.append(cont[0])
        if len(set(code_ids)) != len(code_ids):
            raise TokenBoundaryError("action codes are not distinct tokens")
        logits = self._last_logits(ids)
        sel = logits[code_ids]
        t = self.cfg.action_temperature
        z = sel / t
        probs = np.exp(z - z.max()); probs /= probs.sum()
        # Diagnostic: how much full-vocabulary mass (T=1) the protocol tokens receive.
        full = logits - logits.max()
        mass = float(np.exp(full[code_ids]).sum() / np.exp(full).sum())
        return {"probs": probs.tolist(), "logits": sel.tolist(), "token_ids": code_ids,
                "action_mass": mass, "prompt_tokens": len(ids)}

    # Stage 2: teacher-forced argument scoring -----------------------------------------
    def score_continuation(self, prefix: str, continuation: str) -> dict:
        """Sum of log p(c_r | prefix, c_<r) under the argument temperature.

        The continuation should include its termination marker (EOS)."""
        pre, cont = self._split(prefix, continuation)
        ids = pre + cont
        logits = self.model(mx.array([ids]))[0].astype(mx.float32)
        self.usage.forward_passes += 1
        self.usage.input_tokens += len(ids)
        self.usage.scored_tokens += len(cont)
        t = self.cfg.argument_temperature
        lp = logits[len(pre) - 1 : len(ids) - 1] / t
        lp = lp - mx.logsumexp(lp, axis=-1, keepdims=True)
        token_lp = np.array(mx.take_along_axis(lp, mx.array(cont)[:, None], axis=-1)[:, 0])
        mx.clear_cache()
        return {"logprob": float(token_lp.sum()), "token_logprobs": token_lp.tolist(),
                "tokens": cont, "n_tokens": len(cont)}

    # Generation for full episodes --------------------------------------------------
    def generate_argument(self, prefix: str, seed: int) -> dict:
        mx.random.seed(seed)
        ids = self.encode(prefix)
        sampler = make_sampler(temp=self.cfg.argument_temperature)
        tokens, finish = [], "length"
        for resp in stream_generate(self.model, self.tokenizer, ids,
                                    max_tokens=self.cfg.max_argument_tokens, sampler=sampler):
            if resp.token == self.eos_id:
                finish = "stop"
                break
            tokens.append(resp.token)
        self.usage.forward_passes += len(tokens) + 1
        self.usage.input_tokens += len(ids)
        self.usage.generated_tokens += len(tokens) + (finish == "stop")
        mx.clear_cache()
        return {"text": self.tokenizer.decode(tokens), "n_tokens": len(tokens), "finish": finish}
