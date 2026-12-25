# AIRIE final project report

## Status

AIRIE is a local research prototype for investigating simulated anti-money-laundering transfers. Gates 0–6 have recorded results. Gate 7 completed on 25 December 2026 with local Chrome against the existing loopback Uvicorn server. Gate 8 release audit is recorded in the final progress entry. The tool-assisted workstation is functional on the audited Apple Silicon Mac. No public release is claimed until the remote tag and release are verified.

## Research question and method

The study asks whether point-in-time graph features and evidence-grounded local investigation tools improve analysis of IBM AML World HI-Small synthetic transfers. Five million records were kept in chronological blocks. The sealed interval contains 1,015,564 transfers and 1,797 positive labels. No account label, future edge or same-minute event is used as a historical feature. Logistic regression, Isolation Forest, a frequency rule and tabular and graph LightGBM were compared. Separate development, calibration and sealed periods were used.

The investigation benchmark contains 100 development and 200 sealed controlled cases across facts, graph, policy, multi-step, missing/conflicting and adversarial tasks. A deterministic workflow, ungrounded model, hybrid RAG, fixed graph tool plan and adaptive tool agent were evaluated. Typed claims were verified against the case evidence. Full protocol, denominators and errors appear in [RESULTS.md](RESULTS.md) and [EVALUATION.md](EVALUATION.md).

## Architecture

DuckDB and Parquet hold the private temporal transfer ledger. Historical features preserve direction, account-bank identity, currency and transfer multiplicity. LightGBM produces calibrated ranking scores and additive margin contributions. The local workstation serves a Qwen2.5 7B Q4_K_M model through a pinned llama.cpp Metal build. BGE small English embeddings, SQLite FTS5 and reciprocal rank fusion provide local policy retrieval. The agent uses bounded case-scoped tools and structured evidence checks. React, TypeScript, Vite and FastAPI compose the workstation.

## Findings

Graph-enhanced LightGBM reached sealed AP 0.4138 versus 0.2585 for tabular LightGBM. Recall at a daily 0.5% queue was 27.88% versus 21.26%. Only three 24-hour units covered 99% of observations, and a sparse tail contained 655 positives in 1,108 rows. Seed and unseen-account results vary. Hybrid retrieval Recall@10 was 79.67%, below the 85% target.

The deterministic workflow completed 95% of sealed cases. The adaptive agent completed 66.5%, with 611 supported emitted citation links but only 161 of 252 required factual slots covered. A supported citation says that an emitted link points to its expected source for the claim. It does not mean all required facts were emitted. Incomplete coverage, missing tool steps, or an omitted claim can therefore coexist with perfect support among emitted links. These results do not support autonomous decisions.

## Failure analysis and limitations

The simulator has a sharp late-period prevalence and volume shift. The short temporal horizon weakens uncertainty estimates. The graph model did worse on daily recall for unseen-account cases. Retrieval misses compound evidence requirements. The adaptive agent omitted required slots despite valid citations. UI cases are local research data and must be reviewed by a human. Reports cannot establish criminal conduct. No external institution, real customer, investigator or operational system was evaluated. A conditional GNN was deferred. No production deployment or regulatory compliance is claimed.

## Reproduction

See [README.md](../README.md), [DATA.md](DATA.md), [REPRODUCIBILITY.md](REPRODUCIBILITY.md), [LICENCES.md](LICENCES.md), and [SECURITY.md](SECURITY.md). The setup downloads publisher assets to ignored local paths and requires the audited Apple Silicon Metal environment. No paid service is needed.
