#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test -d .venv || python3.12 -m venv .venv
.venv/bin/python -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and platform.machine()=="arm64" and sys.platform=="darwin"'
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r configs/mac.lock
if ! test -x artifacts/build-tools/bin/ninja || ! test -x artifacts/build-tools/cmake/data/bin/cmake; then
    .venv/bin/python -m pip install --only-binary=:all: --target artifacts/build-tools cmake==4.5.1 ninja==1.13.2
fi
if ! test -d artifacts/llama-src; then
    git clone --depth 1 --revision=cc69a1f76b9990880a6cd7e06e0390260d1f74ab https://github.com/ggml-org/llama.cpp.git artifacts/llama-src
fi
sh scripts/build-runtime.sh
