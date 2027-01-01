# R398: execution-augmented development system

This directory is separate from the controlled paper study. It is a portable subset of the research implementation. The original deployment's launch scripts, cluster checks, machine paths, checkpoints and private input rows are not included. This is **not** a scheduler or a way to resume a previous job.

## How it works

1. `routing371.py` ranks structural regions by condition using precomputed, label-free encoder features. A focus hint is not a verdict. `pipeline.routes` checks the frozen route against the prompt, code, index, group, checks and line bounds.
2. The Lead drafts a hypothesis. Truncated or invalid drafts are not treated as facts. Up to five independent, same-role Reviewer turns receive verified history and the current target. A typed grammar constrains new inputs and edits; a failed case can trigger a search for a single-field passing control.
3. `contract99.py` and the domain modules supply independent expected values **only for supported tasks**. `isolated396.py` runs two isolated copies. Inconsistent observations are unknown. `clauses.py` restricts attribution to supported claims. A passing control does not erase a verified failure.
4. `pipeline.score_items` compares a criterion with and without its own evidence using logits for integers 1–10. This is a diagnostic, not the Advanced score. `pipeline.bridge` includes only complete cards that fit the prompt budget. When a card fits, the runner requests control and scoped Advanced generations with the same per-row seed. No forced score ceiling. `parse377.py` preserves the upstream parser's edge cases; strict diagnostics do not replace it.

## Two ways to check the software

From the repository root:

```sh
python -B Software/R398/demo.py
```

The offline test exercises routing, grammar, paired evidence, attribution, scoring isolation and whole-card budget checks. The input is synthetic. The ordering features, tokenizer, calls and execution responses are scripted. The numeric values are **not measurements**. Only this fixture temporarily registers its exact problem digest to the built-in lucky-number contract.

For a real, optional local GPU run of the same synthetic task:

```sh
python -B Software/R398/run.py --model /path/to/Meta-Llama-3-8B-Instruct
```

This requires a trusted local **safetensors** checkpoint with its original generation configuration, a BF16 CUDA device, PyTorch, Transformers, Accelerate and Linux running as a non-root user. The research host used Python 3.11, PyTorch 2.8.0 (CUDA 12.8), Transformers 4.57.6 and Accelerate 1.15.0. Install these in a separate environment appropriate for your hardware. The worker additionally requires `/usr/bin/bwrap`, `/usr/bin/python3.14`, `/usr/lib/python3.14`, `/lib` and `/lib64`, user namespaces and a writable temporary location in this directory. It fails if isolation checks fail. Never run the worker directly or disable isolation. Use only reviewed inputs on an isolated research host. No network fetch is requested. Model outputs can differ by device and library version. The optional GPU path is not part of the tested CPU replay.

## External R398 inputs

Add `--inputs /path/to/trusted.jsonl` to supply your own eligible records. Each line has exactly two fields: `row` and `route`. Use a fresh output destination per run; output contains raw generated text and observations. No reference ratings should be present. This interface is **not** for arbitrary tasks or the redacted four-criterion archive.

- `row`: `active=true`, `pid`, `group`, original `problem`, Python `answer`, ten `checks`, one or two distinct zero-based correctness indices `cv`, nonempty `options` containing example `input` values for the signature, original Advanced `prompt`, and `tag`. Eligibility uses the original registered task digest and safety checks, not a guessed task type.
- `tag`: nonnegative unique integer `index`, `source`, `prompt_sha256` of UTF-8 prompt bytes, `input_tokens` and `encoded` (digest of the chat token ID list). See `faircode/r98.py` for encoding and canonical JSON hashing.
- `route`: same `index` and `group`, `prompt` equal to the prompt hash, `code` equal to the answer byte hash, `checks` equal to the checklist digest, and `routes.full` with ten nonempty lists of ordered [first line, last line] pairs (one-based, inclusive). Original frozen features and trained HRSG weights are not bundled.
- The runner emits JSON Lines with the Controller state, observations, per-item comparisons, cards actually shown, model calls and Advanced diagnostics. Empty Advanced results mean that no card was shown. The adapter does not calculate benchmark metrics or change archived results.

## Provenance

The pipeline, grammar, contracts, isolation worker, binding rules, R98 request code and parser were copied from the run sources. `inference398.py`, `diagnostic.py` and the structural routing helper retain the relevant functions without the server launcher. `demo.py` and `run.py` are new portable entry points; they do not change the source policies. The original R398 development cohort and the later table-specific experiments are not represented by the synthetic test.
