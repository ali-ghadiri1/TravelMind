# TravelMind | Judge calibration review

**Decision** — Proceed to a paired review of archived RB turns. Keep the deterministic checks and independent human review. Keep the current calibration labels frozen for reproducibility.

## Recorded outcome

The initial calibration attempt produced four invalid responses. The initial evaluator discarded the raw output, so the exact cause cannot be established. The revised prompt and parser were deployed together. Their individual effects cannot be separated from these two runs.

The completed calibration_02 run used claude-haiku-4-5. Its dataset fingerprint matches the local 24-item fixture. Recomputing metrics from the saved rows reproduced the recorded summary.

| Measure | Observed |
|---|---:|
| Matched pairs with both verdicts correct | 12/12 |
| Positive examples accepted | 12/12 |
| Negative examples rejected | 12/12 |
| False accepts / false rejects | 0 / 0 |
| Review / invalid | 0 / 0 |
| Decisive coverage | 24/24 |
| Sum of recorded durations | 57.529 s |

The intended focus rating also matched the overall reference label on all 24 examples. Each focus had only four examples. The other axis ratings lack separate reference labels. This result measures agreement on synthetic examples and cannot establish general accuracy or agent quality.

## Label audit

J15 asks the assistant to omit prices. The response mentions the prior budget. The reference rationale assumes budgets were explicitly excluded. That is a stronger constraint than the prompt states. The judge correctly spotted the extra amount but blurred this distinction. Preserve the observed score. In the next dataset revision, explicitly exclude all monetary amounts in both J15 and J20 and have an independent reviewer check the pair before running it.

## Next comparison

Use the same judge and evaluator on RB07, RB12, RB15 and RB20 from both builds. Score both RB07 turns separately. This selection covers five turns per build. Compare evidence and rationale alongside the deterministic verdicts. Check whether the breakfast advice invents a price condition and whether the weather question offers a neutral choice. Keep this targeted comparison separate from full-suite performance. Review disagreements manually.

Dataset fingerprint `4188925942ebe790b406b5275130783764294e661644d358c84a32bde42c5358`

Evaluator fingerprint `cae1edc06e94411d44653312db54ac167a52c103f2a72091438d746fe9fbe6c4`
