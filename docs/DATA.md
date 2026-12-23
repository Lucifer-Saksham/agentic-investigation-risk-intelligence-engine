# Reproducing the local ledger

Check the terms in LICENCES.md. Run from the repository root on the audited ARM64 Mac after sh scripts/reproduce-mac.sh.

```sh
scripts/mac-python scripts/acquire.py
scripts/mac-python scripts/split.py
shasum -a 256 -c configs/protocol.sha256
scripts/mac-python -m airie.data
scripts/mac-python -m airie.features
scripts/mac-python -m airie.graph
```

Use the build commands once on a clean data directory. A pre-existing DuckDB ledger is protected by CREATE TABLE without replacement. Retain the raw file. Acquisition supports partial transfers and verifies SHA-256 against the initial local fingerprint. Kaggle served CSV directly. We did not receive a separate publisher SHA-256. The digest establishes reproducibility relative to the first acquisition.

Amounts are positive or zero decimal strings. No conversion across currencies. Both bank and account are strings, preserving leading zeros. The reader explicitly assigns source and destination account columns by position. Chronology uses the supplied minute. The logical record number breaks ties for ranking only. The label parquet is reserved for offline training and evaluation. Never expose it in the evidence service. The graph tables contain no labels.

Use scripts/mac-python -m airie.train for baselines and append --graph for augmented fits. Run scripts/mac-python -m experiments.development followed by the printed fit directory to verify restoration. Keep joblib files private. Only load locally produced and verified checkpoints. The development evaluation replays selection inputs with a later calibrator to check implementation. Only selection AP is used for hyperparameter decisions. Probability performance requires forward scoring.
