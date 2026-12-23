# AIRIE working interview notes

## Why investigate transactions as a graph?

A row describes one transfer. A graph connects it to prior activity. An account that receives from many counterparties has a different history from an account repeatedly paid by one counterparty, even at identical total volume. Neither history proves criminal intent. The task is ranking externally simulated AML labels for review. The study does not measure card fraud losses or the quality of real investigations.

In airie/graph.py, for a candidate from u to v at time t, define N(u,v,t) as the number of transfers from u to v strictly before t. Out-degree counts distinct v with N positive. Pair concentration divides N by all earlier outgoing edges from u and defaults to zero for first activity. The reverse statistic is N(v,u,t) for distinct endpoints. Multiple transfers between the same pair increase N but may leave degree unchanged.

**Could row order leak information?** Yes. Several events share a minute. Updating state after each row could make another tied transfer visible without justified timing. Both the tabular and graph queries use a frame ending one minute earlier. The independent fixture in tests/test_graph.py computes the same features by filtering raw events in Python.

## What does a better ranking buy an analyst?

Average precision sums precision at each recall increase, weighted by the increase. A baseline score near prevalence is plausible for an uninformative ranking. ROC area measures the probability a randomly chosen positive outranks a negative, with half credit for ties. Under class imbalance, a low false positive rate can still mean more alerts than an analyst can review. Daily top-budget recall directly asks how many positives enter a fixed review queue.

**What could invalidate a strong result?** The simulator might repeat simple motifs or change the mix near the end. A reused account can be known even without an account ID feature. The horizon is short. Inspect known versus unseen endpoints, disclose the sparse tail, and avoid treating three random seeds as three independent datasets.

## What does calibration change?

The calibrator maps a raw margin s to 1/(1+exp(−a s−b)). A positive a preserves rank. A negative a reverses it. In this run the simple sender-frequency rule produced a negative fitted slope. Always distinguish its original alert ordering from its fitted probability. The Brier score averages squared probability errors. A low score alone is weak evidence under extreme imbalance, so also inspect reliability bins, ranking and alert outcomes.

**How would you explain a boosted prediction?** Sum the tree contributions and bias to reproduce its raw margin, then apply the calibration transformation. The contribution is an attribution under the fitted model. It does not establish causality. experiments/development.py checks additive reconstruction after loading saved models.

## Why did search and generation get separate scores?

Imagine the right policy appears third in a ranked list. Retrieval succeeds at ten, reciprocal rank contributes one third, and a model can still quote a different policy. A valid citation ID might reference the wrong clause. The ledger checks the claimed value against its specific supporting evidence.

Keyword ranking uses SQLite FTS5, which rewards matching tokens with document-length and term-frequency adjustment. Rare identifiers can be useful. BGE turns token sequences into vectors. The attention mask excludes padding. The first hidden-state vector is normalized to length one so a dot product is cosine similarity. Reciprocal rank fusion adds one divided by 60 plus rank for each list in which the record appears. This avoids assuming cosine similarity and BM25 have comparable numeric scales.

**Why avoid a vector database?** The controlled corpus is tiny and case-scoped. Dense matrix multiplication is easy to audit and produces an exact ranking. A much larger corpus would require a measured comparison of memory, indexing cost, query latency and recall before replacing it.

**Does an offline model make data safe?** No. Offline serving limits remote transmission. A malicious passage could still induce a false claim or suggest an unauthorized action. The system needs allowlisted arguments, bounded evidence, loopback authentication, independent verification and human review even when the weights never leave the laptop.
