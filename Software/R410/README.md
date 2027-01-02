# R410-Exec with the R98 Advanced program scorer

The inference CLI uses HRSG routes, an unverified Lead hypothesis, up to five same-role Reviewer turns, replicated observations when available, and a deterministic check of which claims the observations support. A local pass cannot erase a failure. An output mismatch alone does not establish its cause. The final model receives only complete scoped counterexamples and source pointers as supplementary notes, followed by the untouched official prompt. The request record lists omitted items. Item scope constrains the notes, not the model's internal judgment.

Each submission gets one raw Advanced generation, not an average of per-item decisions. There is no A–J mapping, score override, failure cap, repair pass or best-of selection. The adapted R98 seed is 42 + the original zero-based index. Advanced Critique itself uses a continuous random stream. Use the pinned Llama 3 8B Instruct defaults (sampling, temperature 0.6, top-p 0.9), batch 1, 2,048 new tokens and 8,192 context. The supplementary allowance is 256 tokens, reduced to 128 for original inputs over 5,888 tokens. No original prompt may be clipped.

Only after sealing predictions, match the official CodeGen references by source and SHA-256 of the original prompt. Use the original CodeCriticBench `_eval_advanced_coarse` parser (SHA-256 of evaluator: `95a2b54606bf899a91704c19f82444ba16ebc61b9f889fd03be4f6c426702e7d`), retaining its fallback and range behavior. Report MSE (primary), MAE and SER (absolute error ≥ 4). The four comparisons use 10,000 paired sign flips and bootstrap samples clustered by normalized question, seed 42, Holm correction for the four MSE tests. **Upstream privileges and cost differ**: R98 baselines did not execute candidate code or consume extra public test metadata.

## What can be checked offline

From the repository root, with Python 3.12 and assertions enabled:

```sh
python -B Software/R410/smoke410.py
```

The scripted checks exercise the static, public-input and typed paths, positive and negative binding cases, recovery of a complete hypothesis from a cut response, the two-observation rule the unchanged official suffix, and the one-generation fallback. The tests do not run candidate code or measure model accuracy. The lucky-number mapping is registered only for the synthetic typed example.

## Input paths

| Split | Public candidates | Static | Typed | Programs | Routed items |
|---|---:|---:|---:|---:|---:|
| Evaluation | 1,811 | 700 | 0 | 2,511 | 4,880 |
| Development | 305 | 133 | 109 | 547 | 1,063 |

These are initial paths, not counts of successful executions. Public examples must pass the applicability and consistency gates. A line pointer is not a verdict. Constrained free construction is limited to the supported development subset. The study protocol calls for 3,058 fresh routed submissions. A further 142 unmapped submissions use their original prompt without notes, giving 3,200 total across 1,976 question clusters. Report the three strata separately as well. Do not use the routed-item counts as the denominator for R98 metrics.

## Run the software

This directory contains the execution policy, shared modules and the **only** scoring path, R98 Advanced. The [synthetic fixture](../../Data/examples/lucky.json) is needed for the offline check only. Do not use the redacted paper data as inference inputs.

- **Routing and review:** [routing371.py](routing371.py) ranks structural regions using precomputed label-free features. [pipeline.py](pipeline.py) validates frozen route bindings. [method.py](method.py) dispatches to public, static or typed review. [logic410.py](logic410.py) selects follow-up probes.
- **Controller:** [base410.py](base410.py) checks applicability. [isolated396.py](isolated396.py) runs two isolated replicas. [semantic410.py](semantic410.py) binds reproducible events to supported criteria. No hidden tests are inferred from a failure.
- **Final scoring:** [advanced410.py](advanced410.py) and [faircode/r98.py](faircode/r98.py) match the deployed scorer files byte for byte. The intermediate item text built by `score_input` is used for pointer selection and token budgeting only. It is never sent as a separate rating request.
- **Evaluation:** [evaluate98.py](evaluate98.py) checks a complete prediction set before matching ratings. It uses the frozen paired-test functions and [coarse parser](parse377.py). This is separate from the historical four-criterion study.

### Local inference

Use Python 3.11 on a non-root Linux account with a trusted local Llama 3 8B Instruct safetensors checkpoint and one BF16 CUDA device. The primary runtime used PyTorch 2.8.0 (CUDA 12.8), Transformers 4.57.6, Accelerate 1.15.0, tokenizers 0.22.2 and safetensors 0.8.0. Install packages compatible with your device in a dedicated environment. The parent process and isolated worker use different Python versions. The worker requires `/usr/bin/bwrap`, `/usr/bin/python3.14`, `/usr/lib/python3.14`, `/lib`, `/lib64`, user namespaces and a writable temporary location in this directory. Only use reviewed inputs on an isolated research host. Do not run the worker directly or disable isolation. Inference fails if sandbox checks fail.

From the repository root, use fresh private destinations outside the checkout. Set `MODEL` to the checkpoint directory and `WORK` to a private directory with the required files. The output contains **private traces**, not aggregate metrics.

```sh
umask 077
set -C
python -B Software/R410/run410.py --model "$MODEL" --inputs "$WORK/rows.jsonl" > "$WORK/predictions.jsonl"
```

The portable launcher processes each input once. It does not manage cluster resources or provide the original deployment's transaction cache or automatic restart. Never append a partial output to a new run.

### Trusted input schema

Supply one preprocessed JSON object per line. Keep the original zero-based `index`, normalized question cluster ID `group`, untouched Advanced `prompt`, and `tag` with `index`, `source`, `prompt_sha256` (UTF-8), `input_tokens` and `encoded` (digest of chat token IDs; see `r98.ids` and `r98.dig`). Keep reference ratings and hidden tests out of these records.

- Fallback rows have exactly these four fields plus `split` and `arm`, both set to `fallback`.
- Routed rows also provide `split` (evaluation or development), `arm` (public, static or typed), `source`, `pid`, original `problem`, Python `answer`, ten `checks`, `items` mapping zero-based string indices to Correctness Verification or Maintainability, corresponding zero-based integer list `cv`, and `probes`.
- The frozen route `z` contains the same index and group, `prompt` equal to the prompt hash, `code` equal to the answer hash, `checks` equal to the checklist digest and `routes.full` with ten nonempty ranked lists of one-based inclusive [first line, last line] pairs. The study used fixed encoder features. Features and trained weights are not included.
- Public rows use validated records from `public145.collect` with mode, x, y, origin and position. Other rows have empty probes. Only eligible typed development rows set `active=true` and supply nonempty `options` containing example inputs. See [smoke410.py](smoke410.py) for synthetic construction.

### Post-run metrics

The optional full-cohort comparison requires NumPy, the original 3,200 ordered input rows and five aligned prediction files. Supply the four external R98 files in `$WORK/baselines`: `AdvancedCritique.jsonl`, `CodeJudge.jsonl`, `CheckEval.jsonl`, `MAD.jsonl`. Each line must carry the original tag fields at the top level, `method` equal to the file stem, `protocol` equal to `r98.PH`, `generated` text and boolean `eos`. The fifth file is the output of the runner above.

```sh
python -B Software/R410/evaluate98.py seal --rows "$WORK/rows.jsonl" --predictions "$WORK/predictions.jsonl" --baselines "$WORK/baselines" --receipt "$WORK/seal.json"
python -B Software/R410/evaluate98.py score --rows "$WORK/rows.jsonl" --predictions "$WORK/predictions.jsonl" --baselines "$WORK/baselines" --receipt "$WORK/seal.json" --references "$WORK/ratings.jsonl" --official "$EVALUATOR"
```

The first command validates coverage, alignment and calls and writes a local file-hash receipt without reading references. It is not a server attestation. Only the second command reads references: one record per CodeGen submission with `source`, `prompt_sha256` and integer `rating`. Set `EVALUATOR` to the trusted, pinned upstream Python evaluator; its hash is checked before import. Without `--official`, the bundled extraction runs alone and reports `official_verified=false`. Output gives overall and split-level metrics, bootstrap intervals, unadjusted and adjusted p-values. Differences are FAIR-Code minus baseline; lower errors are better.

**Scope.** The study uses more than one hardware/software backend, including a short segment on PyTorch 2.10.0 and Accelerate 0.32.1. Outputs may differ across environments. Earlier development and partial diagnostics were inspected. No new benchmark results, private prompts, model weights, raw outputs, references or machine-specific launch scripts are included in this software release.
