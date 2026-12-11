# Symbolic execution comparison — result v1

**The locked gate was met.** A generic expression evaluator with supplied role bindings matched a separately implemented process oracle in all 12 synthetic cases. The prompt-only arm, local `qwen3.5:2b`, received the same distributions, rule and bindings as text. All model responses were valid JSON; no retries. See the [prospective plan](TRANSFER-EXECUTION-PLAN.md).

| Family (4 matched each) | Prompt only | Correct symbolic | Reversed binding |
|---|---:|---:|---:|
| Consecutive successes | 0.212984 | 0 | 0.008946 |
| Strict time race | 0.085117 | 0 | 0.263947 |
| Temporary overflow | 0.045924 | 0 | 0.246212 |
| Macro squared probability error | 0.114675 | 0 | 0.173035 |

Constant 0.5: **0.084155**. These errors are measured against exact event probabilities; they are not calibration estimates. In `streak-3`, the model answered 60%, correct execution gave 3.52% and reversed binding gave 19.32%. The evaluator and oracle share the distribution and world enumeration but implement event logic separately; the streak probabilities were also checked against a closed form. The lock and raw answers were checked against one another and the reported errors recomputed.

## What the result supports

When the rule and role binding are correct and provided, an external executor can handle these computations that this particular prompt-only model did not reliably perform. Reversing the supplied binding can worsen performance: execution does not rescue a bad mapping. The experiment deliberately gives the executor a hand-authored structure, so its agreement with the oracle is primarily **an implementation check**, not evidence that Augnis discovers structure or outperforms a model using a calculator. No graph update was tested. Do not compare the absolute scores here to the earlier reserve, which used binary labels rather than exact probabilities.

Next experiment: freeze a source rule library and fresh targets, hide the binding, and score automatic mapping against semantic retrieval and shuffle controls, with the same executor behind every mapping arm. Include no-fit cases and measure abstention as well as downstream error.

Local artifacts, excluded from Git: `research/runs/transfer-execution-v1/`. Lock SHA-256: `9870f07aa4b6551f23b3dafe356715c8e4eefde5bfc1277c868becd10c7bc137`.
