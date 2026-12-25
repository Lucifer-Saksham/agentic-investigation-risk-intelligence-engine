# AIRIE research record

## E3 • Supplemental evidence retrieval

The controlled corpus supplies a common anchor to every system. Exclude the anchor from retrieval targets and exclude cases with no other positive. Use the first ten unique evidence IDs and macro-average the fraction of expected IDs recovered. The MRR denominator uses the same eligible cases. See experiments/retrieve.py and docs/RAG.md.

|Method|Dev Recall@10|Sealed Recall@10|Sealed MRR|
|---|---:|---:|---:|
|Keyword|0.8449|0.7547|0.7266|
|Semantic|0.8455|0.6797|0.7035|
|Hybrid|0.8954|0.7967|0.7835|

Hybrid search led on the sealed split and missed the 0.85 target by 5.33 percentage points. The eligible population was 78/100 during development and 172/200 at test. The largest deficit was multi-step retrieval, averaging 0.5306 coverage over 40 cases. Factual aggregates averaged 0.6215 over 30, graph questions 0.9292 over 40, adversarial tasks 0.9000 over 20, conflicts 1.0000 over nine and policy tasks 1.0000 over 33. These are different case families with repeated templates, not samples from a real investigator population.

A single lexical clause can completely support a policy lookup. A transfer total can require several separate records with similar descriptions. A ten-item text budget competes with distractors and cannot in general guarantee closed-set arithmetic. Structural retrieval and explicit coverage checks should be evaluated separately. The measured gap alone does not establish why any particular source ranked low. No retuning followed this test.

## E1 and E2 • Predictive intelligence

The sealed interval contains 1,015,564 simulated transfers, 1,797 positives, 0.177% prevalence. The primary seed is 17. The graph booster adds five strictly historical features to the matched tabular recipe. The two boosted families selected the same leaf settings but different stopping points. AP uses raw ranking. Probabilities use separate sigmoid calibration. Daily budgets round upward and break ties using logical edge ID. F1 is measured at the point threshold calibrated before test, separate from the review queue.

|Method|AP|ROC area|Daily precision at 0.5%|Daily recall at 0.5%|Brier|ECE|Point F1|
|---|---:|---:|---:|---:|---:|---:|---:|
|Frequency|0.0014|0.3221|0.0022|0.0061|0.001767|0.000716|0.0100|
|Logistic|0.1166|0.9608|0.0563|0.1592|0.001662|0.000437|0.1370|
|Isolation Forest|0.0030|0.6428|0.0030|0.0083|0.001766|0.000731|0.0038|
|Tabular boosting|0.2585|0.9379|0.0751|0.2126|0.001547|0.000664|0.1246|
|Graph boosting|0.4138|0.9417|0.0985|0.2788|0.001292|0.000273|0.1781|

The primary paired AP difference was +0.1554. Its descriptive 95% moving-block range was +0.0887 to +0.1906. Recall increased by 6.62 percentage points, with a range of +0.21 to +11.07 points. All 2,000 paired resamples were valid. Only three of eleven 24-hour units cover 99% of the observations. Treat these intervals as weak descriptive evidence. The calibration threshold yielded 1,108 true positives, 9,537 false positives, 689 misses and 1,004,230 true negatives for graph boosting. Its resulting alert count is far above a daily 0.5% queue. Aggregate calibration error can hide large errors in rare high-risk groups.

|Population|Rows|Positives|Tabular AP|Graph AP|Tabular recall|Graph recall|
|---|---:|---:|---:|---:|---:|---:|
|Both accounts known|1,013,445|1,727|0.2528|0.4135|0.2125|0.2826|
|Any unseen|2,119|70|0.4289|0.4321|0.2000|0.1857|
|Through September 10|1,014,456|1,142|0.1612|0.2589|0.3257|0.4308|
|Sparse tail|1,108|655|0.8054|0.8827|0.0153|0.0137|

Cohort recall reranks the daily queue within each cohort. Gains were concentrated among known accounts. Unseen-endpoint recall declined slightly. The tail held 36.45% of positives in about 0.11% of rows. This large composition shift inflates pooled AP relative to the earlier horizon and makes the daily capacity constraint particularly severe. Report it prominently. The data alone cannot establish the simulator's cause.

Seeds 41 and 73 gave AP 0.2379 and 0.2348 for tabular, 0.3263 and 0.4420 for graph boosting. The graph result varies substantially with seed. These are repeated fits on one horizon. No claims of external validation, financial impact or real-world effectiveness follow.

Private records in artifacts/forward-v1 include score arrays, input hashes, per-fit curves, calibration bins, confusion counts, timing, memory, threshold sensitivity and daily budgets at 0.1%, 0.5% and 1%. See experiments/predictive.py and airie/uncertainty.py.
