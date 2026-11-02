#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if ! test -d .venv; then
    python3.12 -m venv .venv
fi
if ! .venv/bin/python -c 'import platform,sys; raise SystemExit(0 if sys.version_info[:2]==(3,12) and platform.machine()=="arm64" and sys.platform=="darwin" else 1)'; then
    echo "Existing .venv is not macOS ARM64 Python 3.12; it was preserved. Rename it before setting up AIRIE." >&2
    exit 2
fi
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r configs/mac.lock
.venv/bin/python -m pip check
if ! test -x artifacts/build-tools/bin/ninja || ! test -x artifacts/build-tools/cmake/data/bin/cmake; then
    .venv/bin/python -m pip install --only-binary=:all: --target artifacts/build-tools cmake==4.5.1 ninja==1.13.2
fi
if ! test -d artifacts/llama-src; then
    git clone --depth 1 --revision=cc69a1f76b9990880a6cd7e06e0390260d1f74ab https://github.com/ggml-org/llama.cpp.git artifacts/llama-src
fi
sh scripts/build-runtime.sh
scripts/mac-python -c 'import sqlite3,duckdb,onnxruntime,tokenizers,lightgbm,numpy as np; db=sqlite3.connect(":memory:"); db.execute("create virtual table f using fts5(body)"); x=np.arange(80).reshape(40,2); model=lightgbm.LGBMClassifier(n_estimators=1,n_jobs=2,verbosity=-1).fit(x,x[:,0]>35); assert model.n_features_in_==2 and duckdb.sql("select 42").fetchone()==(42,) and "CPUExecutionProvider" in onnxruntime.get_available_providers(); print("Python 3.12, OpenMP, DuckDB, FTS5, ONNX Runtime and tokenizers verified")'
artifacts/runtime/bin/llama-server --version
