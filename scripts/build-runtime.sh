#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/artifacts/build-tools/cmake/data/bin:$PWD/artifacts/build-tools/bin:$PATH"
test "$(git -C artifacts/llama-src rev-parse HEAD)" = cc69a1f76b9990880a6cd7e06e0390260d1f74ab
cmake -G Ninja -S artifacts/llama-src -B artifacts/runtime -DCMAKE_BUILD_TYPE=Release -DGGML_METAL=ON -DGGML_OPENMP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF
cmake --build artifacts/runtime --target llama-server -j 5
