# AIRIE — Agentic Investigation & Risk Intelligence Engine

An independent research prototype for checking the evidence behind a ranked payment. A graph-enhanced LightGBM model prioritises synthetic transfers. An investigator chooses one of seven questions and reviews cited facts, missing evidence or disputes. The score is a prioritisation signal. It cannot establish wrongdoing.

![Fictional investigation in AIRIE](screens/workspace.png)

## Explore the static demonstration

[Open the recorded fictional demonstration](https://lucifer-saksham.github.io/agentic-investigation-risk-intelligence-engine/)

With Node 22 and npm, from the repository root run

```sh
cd frontend
npm ci
npm test
npm run build:demo
npm run test:demo
npx --no-install vite preview --mode demo --outDir dist-demo --base /agentic-investigation-risk-intelligence-engine/ --host 127.0.0.1
```

Open the printed repository subpath. Browser tests require installed Chrome. No data download, inference or credentials are needed to use the built demo. Hash routes work on static hosting. The deployment workflow serves only the static demonstration from the main branch.

* Select Orion and replay the reciprocal check. Click the aggregate citation and inspect its scope.
* Compare outflows to policy for Vale (dispute), Maple (no rule) and Mist (exact equality). Elm has no earlier events. Moon illustrates a reverse transfer without a prior forward payment.
* Toggle recorded AI and compare the disposition with deterministic execution. Evidence Explorer filters supplied rules, transactions and receipts. Reports export the original fictional JSON. Live review writes are unavailable.

The six original ledgers use fictional N-prefixed accounts and arbitrary illustrative scores and margin contributions. Paid and received amounts are equal in these USD examples. All 42 deterministic and 42 Qwen 7B investigations were recorded through AIRIE’s structured investigator and verifier on in-memory DuckDB ledgers. Event summaries retain timing and tool names without generation traces. The recordings are demonstrations separate from research benchmarks. The independent test in frontend/demo.test.mjs recomputes each expected answer.

## Architecture and results

React and TypeScript share one interface across a recorded adapter and a loopback API. The local FastAPI engine uses DuckDB, Parquet, calibrated LightGBM, SQLite FTS5 and BGE rank fusion. Deterministic checks are recommended. Experimental Qwen via llama.cpp selects constrained tools. Exact totals come from every eligible prior row, separately from the 20-transfer graph preview. A verifier checks citations and coverage before a conclusion can be released.

The synthetic ledger contains 5,078,345 transfers. Training, selection, calibration and forward evaluation use chronological blocks. Only strictly earlier information enters historical account features. There is no graph neural network.

| Forward model | Average precision |
| --- | ---: |
| Frequency | 0.001430 |
| Isolation Forest | 0.002995 |
| Logistic regression | 0.116591 |
| Tabular LightGBM | 0.258477 |
| Graph-enhanced LightGBM | 0.413843 |

On 1,015,564 forward synthetic transactions, graph-derived features raised AP from 0.258477 to 0.413843 (+60.1% relative). Daily recall at 0.5% capacity rose from 21.26% to 27.88%. The final 1,108 rows contain 655 positives, materially affecting pooled results. Recall declined when reranking unseen-account transfers within their cohort. Historical hybrid Recall@10 reached 79.67%, below 85%.

AP summarises precision across recall levels. Its relative change is not an accuracy gain. Historical hybrid retrieval reached 89.54% on development. On the sealed set, keyword, semantic and hybrid Recall@10 were 75.47%, 67.97% and 79.67% across 172 eligible requests. All methods reached 100% on the simpler fresh policy probes, which could not distinguish them.

Historical strict completion was 95% deterministic and 66.5% adaptive across 200 cases. Separate Qwen 1.5B and 7B pilots completed 6/100 and 7/100. Their protocols differ from the fresh evaluation.

On a separate frozen evaluation, strict completion including correct withholding was 55/55 deterministic and 49/55 AI-assisted. AI missed 90%. Five additional invalid requests were rejected. Completion measures evidence handling. These results do not demonstrate effectiveness in real banks.

Against the migration baseline on the same fictional cases, AI completion rose from 50.91% to 89.09%. Warm median latency fell from 2.41 to 1.18 seconds on the research Mac, excluding model launch and browser polling. Required facts covered (84/85) and correct citations (103/104 emitted) measure different things. Six AI investigations failed strict scoring, including one mishandled conflict. No verified answer failed the independent checks in this small evaluation. There is no validation for regulated operations or production security.

![Research comparison](screens/research.png)

## Source guide and quick checks

- [Temporal features](airie/features.py), [graph features](airie/graph.py), [training](airie/train.py) and [forward evaluation](experiments/predictive.py) cover the ranking experiments.
- [Retrieval](airie/retrieval.py), [investigation](airie/agent.py), [tools](airie/tools.py), [evidence](airie/evidence.py), [workspace](airie/workspace.py) and [API](airie/server.py) implement local review.
- [Application](frontend/src.tsx), [recorded adapter](frontend/demo.mjs) and [fictional case definitions](scripts/record_demo.py) show how the demonstration works. The authoring script replaces the recording file when run. It is unnecessary for playback.
- [Original protocol](docs/RESEARCH_PROTOCOL.md) and [original criteria](docs/ACCEPTANCE_CRITERIA.md) describe historical targets. The fresh strict evaluation separately required correct evidence handling for 45 answerable cases, five missing policies and five disputes. The [independent scorer](experiments/v2_score.py) checks coverage and dispositions.

For fixture tests with Python 3.12, from the repository root run

```sh
sh scripts/setup-dev.sh
scripts/dev-python -m pytest -q -m 'not local_assets'
shasum -a 256 -c configs/protocol.sha256
```

## Local engine and reproduction limits

The browser demonstration is self-contained. For a separate live installation, use an Apple Silicon Mac with Metal, Python 3.12, Xcode command line tools and Git with revision checkout. Read upstream terms first. A fresh setup downloads large licensed assets and builds the pinned native runtime. Run only on a trusted machine in a separate checkout.

```sh
sh scripts/reproduce-mac.sh
scripts/mac-python scripts/acquire.py
scripts/mac-python -m airie.data
scripts/mac-python -m airie.features
scripts/mac-python -m airie.graph
scripts/mac-python scripts/models.py 3 2
```

A trusted matching checkpoint and calibrated score pair with sidecars are required. On a fresh installation without these, use the following sequence only for independent reproduction. Replace the placeholders with the explicit outputs, keeping the selected seed and configuration.

```sh
scripts/mac-python -m airie.train --graph
scripts/mac-python scripts/score_model.py --fit-directory FIT_DIR --checkpoint CHECKPOINT.joblib
scripts/mac-python scripts/activate_model.py --fit-directory FIT_DIR --checkpoint CHECKPOINT.joblib --prediction SCORE_FILE.npz
npm --prefix frontend ci
npm --prefix frontend run build
scripts/mac-python -m uvicorn airie.server:app --host 127.0.0.1 --port 8765
```

Open the loopback server on port 8765. Never expose it publicly or load untrusted serialized models. The dated local queue, live tools and saved reviews need local assets. The optional archival research API needs additional private outputs. The original fictional v1 generator is included with its historical protocol. The v2 fixture builder and ledger adapter are limited to development tests. The sealed v2 generator, private runner, serialized benchmarks, keys, historical outputs, trained artifacts and replay checkout are excluded. Historical analysis scripts that read those outputs and the archival system lock are reference material. The active asset configuration is configs/runtime.json. Exact historical replay requires the separate research archive. Research and Methodology describe populations, chronological splitting, calibration and limitations. No unseen benchmark should be used to tune a system.

## Rights

AIRIE source and original fictional demonstration content are distributed under the [MIT licence](LICENSE). Dependencies retain their own terms. See the [bundled notices](frontend/public/notices.txt). [IBM HI-Small](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml/versions/8) is synthetic and subject to [CDLA-Sharing-1.0](https://cdla.dev/sharing-1-0/). See [Altman et al.](https://arxiv.org/abs/2306.16424). Obtain [Qwen](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) (Apache-2.0) and [BGE](https://huggingface.co/BAAI/bge-small-en-v1.5) (MIT) separately under their publisher terms. No dataset rows, model weights, prediction arrays, local reports or native binaries are distributed here.


## Release history

Version 2.0.0 preserves the original public history and v1.0.0 release. An older test referenced a synthetic transaction identifier. The reference is absent from this snapshot but remains in earlier history. The project owner accepted this exception to the publication policy given uncertainty over the licence treatment of that isolated index. No underlying transaction data is distributed with this snapshot.
