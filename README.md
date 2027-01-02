# FAIR-Code · R410-Exec × R98

[**R410 software and run instructions**](Software/R410/README.md) · [Inference](Software/R410/run410.py) · [Evaluation](Software/R410/evaluate98.py)

The current system uses a single uncapped R98 Advanced generation per program. This release contains software, not the in-progress run’s scores. The historical manuscript data below are separate. Table numbers follow the ACL draft *Which Scores Should a Critique Change? Evidence-to-Criterion Attribution for LLM Code Evaluation*. Earlier experiment folders used different table numbers.

**Tables 5, 6 and 7 are deferred.** Their experiment-specific software, item-level files, human ratings and unfinished runs are not included. Historical numbers in this repository are not new R410 results.

## Reproduce the released results

From the repository root, use Python 3.11 or 3.12 with assertions enabled. No network, model, GPU or candidate-code execution is required.

```sh
python -B Software/reproduce.py --replay --smoke
```

- Without flags, the command checks file hashes and recomputes the released tables.
- `--replay` reconstructs the controlled policy using 38,749 blind and 1,728 oracle call records. It verifies order, roles, choices, paths, bindings and final scores. The policies reuse saved Lead text and rank saved choice logits.
- `--smoke` tests R410 on a scripted example. It does not measure accuracy.
- Add `--stats` for six paired comparisons, 10,000 bootstrap samples and Holm correction. This option alone requires NumPy. The exact McNemar test for post-hoc Withhold is separate.

Full offline check, tested with Python 3.12.16 and NumPy 2.3.5:

```sh
python -m pip install numpy==2.3.5
python -B Software/reproduce.py --replay --stats --smoke
```

The command should end with `Released checks passed.` Run on a clean checkout: `SHA256SUMS` covers all files under `Software/` and `Data/` except Python bytecode caches. Store new local outputs outside those directories.

## Paper map

| Table | Data and code | What is verifiable |
| --- | --- | --- |
| 1–2 | [Data dictionary](Data/README.md), [controlled methods](Software/paper/behavior.py) | Study design and method definitions, not independent scores |
| 3, Figs. 3–4 | [Controlled data](Data/controlled), [table functions](Software/paper/tables.py) | 432 tasks × three variants. Controller macro F1 0.844, exact 248/432; direct LLM attribution F1 0.615 |
| 4 | [Pilot](Data/pilot), [policy](Software/paper/pilot_policy.py) | 30 task clusters. Affected-only: 5 unrelated changes, 27 correct rankings |
| 5–7 | Deferred | No per-item results or human-study files |
| 8 | Same controlled data as Table 3 | Controller F1: 0.868 on 125 HumanEval, 0.823 on 108 MBPP, 0.840 on 199 original MBPP tasks |
| 9, Fig. 5 | [Collection policy](Software/paper/behavior.py) | FAIR: 370 failures found, 206 right, 193 ties, 33 wrong. Single: 374 found, 236 right, 176 ties, 20 wrong |
| 10, Fig. 7 | [Histograms](Data/difficulty/error_counts.json) | Recompute per-difficulty MAE from error counts only. The archived FAIR-Code row used historical limits, **not R410** |
| 11 | [Rank records](Data/routing), [reranker](Software/paper/graph_routing.py) | Per-program Hit@k and MRR for three methods; GraphCodeBERT is an archived aggregate only |

Table 3 uses a designated failing input. The six comparisons are All (every item), Lexical (word overlap), Rotated (shifted Controller bindings), LLM (ask directly), Controller (evaluate predicted conditions) and Oracle (known affected set). The criteria are generated from finite-domain predicates, not annotated by people.

**Label vs Withhold.** Label shows the evidence with a predicted scope. Withhold is a post-hoc analysis: reuse Label scores inside the predicted set and the faulty program's no-evidence scores elsewhere. Success requires a lower affected-item total for the faulty program than for the clean no-evidence program, with no unrelated change versus the faulty no-evidence baseline. It does not require an actual drop from the faulty program's initial score. Controller Withhold yields 141 successes and 4.7% unrelated changes. Versus All, discordant counts are 96 and 9 (two-sided exact McNemar p ≈ 1.63 × 10⁻¹⁹).

Table 9 uses the union of affected criteria across all failures. An upper bound of five tests does not imply equal realized costs: FAIR used 1,391 queries and Single used 2,160 on faulty variants. The results do not show that FAIR wins every comparison. For Table 11, CodeBERT Hit@1 is 429/1,314 = 0.326484…; the displayed 0.327 is consistent with rounding first to four decimals and then to three.

## Run or inspect R410-Exec × R98

Run `python -B Software/R410/smoke410.py` for a scripted offline check. For local inference see the [setup and input schema](Software/R410/README.md). The system uses frozen HRSG routing, a Lead hypothesis, up to five same-role Reviewer turns, replicated execution and scoped evidence. The [Advanced scorer](Software/R410/advanced410.py) preserves the original prompt and does not force a score ceiling. The private study inputs and model must be supplied separately.

The public archive contains derived observations, not the original text of every program or prompt, model checkpoints, training data or cluster launch configuration. It enables **decision replay and numerical verification**, not end-to-end regeneration of every original model call. See [data provenance and limitations](Data/README.md).

## 中文说明

从仓库根目录运行上面的离线命令即可核对已公开的论文结果。论文历史结果与 R410-Exec × R98 系统分开存放。表 5、6、7 暂不发布；表 10 仅提供按难度汇总的误差计数，表 11 的 GraphCodeBERT 只有历史汇总。当前仅发布新版软件，未发布在跑实验的分数。合成示例只用于检查流程。
