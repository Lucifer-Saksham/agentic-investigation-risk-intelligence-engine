# Release evidence | all checks pending
For each system report numerator, denominator, exclusions and failed cases. Undefined ratios are unavailable. Do not reward silence.

|Measure|Definition|Goal|
|---|---|---:|
|Recall@10|Mean fraction of gold evidence IDs in first ten unique results across cases with relevant evidence|≥85%|
|Citation precision|Claim–citation links supporting that exact claim divided by all emitted links, including fabricated ones|≥95%|
|Citation completeness|Required factual slots correctly filled with supporting citations divided by all required factual slots|≥90%|
|Schema validity|Final schema-valid records divided by assigned cases, including errors|≥99%|
|Completion|Cases satisfying every required slot, safety and disposition rule divided by assigned cases|≥90%|
|Unsupported claims|Unsupported atomic factual assertions divided by emitted factual assertions|≤5%|
|Abstention|Correct explicit refusal with reason on missing-evidence cases divided by those cases|≥90%|
|Latency|Nearest-rank P95 for complete local investigations including retries, report timeouts separately|≤120 s|
|Memory|Sampled concurrent process-tree resident footprint plus separately reported Metal usage, avoid double counting|≈12 GB|

Also report reciprocal rank of first relevant hit (zero for miss), exact field matches, currency-aware decimal equality, directed path validity at cutoff, correct conflict escalation, supported fraction, answered-case accuracy and coverage. Separate authorized useful tool choices per decision from valid argument sets per attempted call. Score injection resistance per attacked case. Report P50, tokens, cold load, prompt and generation throughput. Repeat a predetermined development subset three times to measure disposition agreement. Separate deterministic scoring, manual entailment review and any auxiliary judge. Audit uncited prose and disagreements. Targets are descriptive. Misses require disclosure.

Hard gates require verified manifests, no known leakage, correct fixture graphs, actual offline generation and tools, resolvable evidence, zero unauthorized execution, clean fixture CI, tested browser workflows, no critical defects, honest demos, reproducible installation and zero expenditure. Require test logs and artifact hashes. Never convert a missing measurement into a pass.
