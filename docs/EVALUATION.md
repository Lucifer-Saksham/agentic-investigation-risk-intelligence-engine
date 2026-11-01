# Evaluation log

## Before sealed inference

E6 is a development pilot. Both models receive identical evidence scopes, frozen cases, tool sets, deterministic decoding, schema and total generation cap. History is limited to the latest 20 anchor-incident events before observation. Policy retrieval uses the first five hybrid clauses. The model may finish, request history or search policy, then use its observation to choose again. The last call asks for cited values. The returned values are research outputs and must never be taken as verified reports.

The pilot passes the **names** of required slots, which can be informative about the disposition in gap tasks. Keep original results and report a separate diagnostic excluding the gap family. The pilot requires exact value strings and exact support sets. An extra unrelated source fails a slot even when its value is correct. An unfilled slot fails completion but is not an emitted unsupported assertion. Pilot completion for missing tasks checks disposition only. The release metric additionally requires an explicit reason. Use a neutral envelope for the final systems. Keep the frozen questions and answer keys intact. Do not pass a disposition-derived field list to the final model.

Formal comparison requires the final scorer to validate typed numbers, case scope, polarity, timestamps, full citation support, uncertainty and correct handling of missing and conflicting evidence. Raw pilot outputs are isolated. A timeout, truncated response or exception is a failed attempt. Failed attempts may lack token counters, so recorded totals are lower bounds. Show each failure category.

### Controlled retrieval

The development retrieval experiment reads the frozen evidence and keys in separate lists. It excludes common anchor evidence from retrieval targets, ranks only supplemental sources, and evaluates search without consulting generated text. Every ranking is in the private retrieval JSON. Keep it separate from tool retrieval, which has its own eligibility filters.

### Predictive evaluation

The date split and model selection are fixed. Evaluate preserved models without refitting. Record the selected threshold, prevalence, cohort sizes and the count of false positives at each alert budget. Threshold sensitivity uses the fixed calibrated threshold and half and double its value. Performance on the calibration interval is insufficient to claim forward reliability. A later end-of-day ranking does not imply the same recall under real-time alert dispatch.

## E6 result, development only

|Qwen size|Complete|Complete excluding gaps|Returned JSON|Citation precision|Strict unsupported|P95 seconds|
|---|---:|---:|---:|---:|---:|---:|
|1.5B|6/100|4/87|98/100|79/988|111/119|3.19|
|7B|7/100|0/87|100/100|129/440|101/119|7.98|

Both the specified rule and the sensitivity analysis choose the larger model because the smaller model has a higher unsupported rate. This gives no evidence that 7B can reliably author an investigation report. All seven successes were gap questions. Several outputs matched a value while choosing an incorrect disposition or citing unrelated records. The grammar constrained token structure without adequately conveying each field's meaning. Use model decisions for tool selection and restrict live assertions to verified typed claims. A failed check requires abstention. Do not treat pilot accuracy as final system performance.

The 7B pilot sampled combined server and parent RSS peaked at 5,051 MiB over 283 samples. Only three small-model samples were available. Do not compare peaks or add Metal allocation to RSS. The per-call average decode rates on responses with timing data were 86.69 and 27.43 tokens/s. See experiments/selection.py for the separate full and non-gap calculations.

## System freeze before final scoring

S0 uses deterministic intent rules, S1 the anchor and ungrounded direct generation, S2 top ten hybrid supplemental evidence with direct generation, S3 a fixed intent plan with structured tools and top five hybrid policy clauses, S4 adaptive constrained choices with the same structured tools and policy scope. The latter two use computed facts and a model disposition with deterministic verification. All share the same question and anchor. The S3 versus S2 contrast includes constrained synthesis and verification, so cannot isolate the causal effect of graph retrieval. Report the no-relationships S4 ablation separately. Use the logged pre-verification candidate as the no-verification ablation. Keep the unchanged benchmark keys, no field-name hints derived from keys, and evaluate extra claims as failures. Score exact atomic fields, citation links, complete source sets, and reason-bearing abstentions. Tool usefulness is source overlap with gold evidence per actual call. Record raw traces and errors. Include three repeats of the ten predetermined S4 development cases. No test-driven tuning.
