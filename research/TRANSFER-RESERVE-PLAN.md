# Mechanism transfer — reserve plan v1

Local prospective lock for this run, not an external preregistration. The earlier smoke run only guides engineering; none of its cases or rule families are included here. Do not tune prompts, model or analysis based on reserve output. Any later revision requires a new reserve.

## Design

Use Qwen `qwen3.5:2b` with the smoke run's structured response contract, temperature 0, generation seed 17 and a 64-token cap. Run one response per case and arm, without retries. The facts and the source-case descriptions are identical across arms; the only manipulated information is a proposed mapping (none, correct, or wrong). Mappings are hand-authored, not discovered by Augnis. In the two mapped arms the same sentence template differs only in the source label. The wrong mapping rotates across families. The target facts specify the problem, not the answer. No case identifier, family label or computed outcome is sent to the model.

Fixed reserve: four new mechanism families (quorum threshold, capacity clipping, parity reversal and alternative-path reachability), four synthetic cases per family, two Yes and two No per family. Cases are deliberately designed to test model use of supplied structure, not sampled from real-world forecasts. The contrast is within case; families are the units for assessing consistency. Freeze exact prompts, cases, model tag, analysis and code hashes before the first reserve inference. Keep raw outputs local.

## Primary analysis and decision rule

Use Brier loss against machine-computed outcomes. For each family and arm, score on cases valid in all three arms. Report coverage by arm, paired counts, per-family differences, and the equally weighted mean of the four family scores per arm. Positive delta means the correct mapping has lower loss (`control minus correct`). Also report constant 50% on the same cases. No imputation, reruns, significance tests or calibration claims. Retain all errors in the audit trail.

The pilot is a **positive reserve signal** only if all of these conditions hold: at least three valid matched cases in each family, a macro Brier gain of at least 0.05 against **each** control, and strictly lower family Brier than **both** controls in at least three of the four families. Otherwise report that the gate was not met (or is unevaluable if coverage is insufficient). This is a practical gate, not a population inference. Even if it passes, the test would not establish automatic bisociation, graph learning, broad generalization or proximity to AGI.
