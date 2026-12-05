# Iteration 00b: The harness as a YAML file

**Status:** Done.
**Type:** Refactoring, not an experiment. Nothing about the model or the harnesses is supposed to change.

## Concepts

- **Harness:** the program around the model. It decides exactly which text the model reads at each step.
- **YAML:** a simple file format for settings and texts, readable by both people and programs.
- **Interpreter:** the part of the code that reads a YAML file and does what the file says. The interpreter contains no texts or settings of its own.

## The problem we solved

Before this step, a harness was just three digits, e.g. `H101`. All texts (instructions, error messages, hints) lived inside the Python code.
If someone changed a sentence in the code, `H101` became a different harness without the name showing it.

Now each harness is **one file**: `configs/harnesses/H101.yaml`. The file contains every text and setting.
A harness is exactly defined by **the file + the interpreter version** (git commit). Both are saved with every result.

## Question

**Do the new YAML-based harnesses give the model exactly the same text as the old code did?**

| Outcome | Meaning | Decision |
|---|---|---|
| Identical text in every case we test | The refactoring changed nothing. Results before and after are comparable. | Move on. |
| Any difference, even a single character | The refactoring changed the harness. | Fix before moving on. |

## How we checked

1. **Before the refactoring** we saved the exact text for all 8 harnesses × 18 history lengths = 144 cases (`tests/golden/prompts_pre_yaml.json`).
   The history was built so that every branch of the code is exercised: all 11 error categories, successful queries, long results that get truncated, empty history.
2. **After the refactoring** the tests compare the new text with the saved text, character by character.
3. **Do the tests test anything?** We deliberately changed a period to an exclamation mark in one file, and the tests failed. We changed a shared text in only one file, and the test "only the factors may differ" failed. Both files were restored afterwards.
4. **With the real model:** the same probe as in iteration 00 was run again.

## Result

| Check | Result |
|---|---|
| 144 saved cases, messages and full prompt | Identical |
| The 8 harnesses differ only in the three factor fields | Yes |
| Malformed YAML files (missing/unknown fields, invalid values) | Rejected with an error message |
| Real model: difference in logits and SQL log probabilities vs. iteration 00 | **Exactly 0** |

All 165 tests pass.

**Decision:** move on.

## What we gained

- **Memory can be changed without changing code.** A window of 3 steps is `memory: {mode: window, size: 3}`. Iteration 01 will probably need this.
- **The textual baseline B3** in the README needs "canonical specifications" of harnesses. The YAML files are exactly that.
- **Long term:** an algorithm that is meant to improve harnesses has something concrete to change: the file.

## Limits

- YAML can only express what the interpreter already supports. To test a new *kind* of harness, e.g. one where the model summarizes the history itself, the interpreter must first gain that capability in code.
- **The code version was not yet recorded** at the time, because nothing had been committed (results show `commit: null`). Resolved by the first commit (`1f3f7ff`).

## Observation (may become a question later)

With short memory, the first step says "earlier steps are not shown" even though there are no earlier steps. The wording is slightly misleading. We do not fix it now, because that would change the harness. It belongs in the iteration about the memory window, if there is one.
