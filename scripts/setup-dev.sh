#!/bin/sh
set -eu
root=$(CDPATH='' cd "$(dirname "$0")/.." && pwd)
python=${PYTHON:-python3.12}
venv=${AIRIE_DEV_VENV:-$root/.venv-dev}
if ! command -v "$python" >/dev/null 2>&1; then
    echo "Python 3.12 is required. Set PYTHON to a Python 3.12 executable." >&2
    exit 127
fi
if [ ! -x "$venv/bin/python" ]; then
    mkdir -p "$(dirname "$venv")"
    "$python" -m venv "$venv"
fi
if ! "$venv/bin/python" -c 'import sys; raise SystemExit(0 if sys.version_info[:2]==(3,12) else 1)'; then
    echo "The selected AIRIE development environment must use Python 3.12; existing files were preserved." >&2
    exit 2
fi
if [ "${AIRIE_OFFLINE:-0}" = 1 ]; then
    if [ "$(uname -s)" != Darwin ] || [ "$(uname -m)" != arm64 ]; then
        echo "The current hash-locked offline wheelhouse is specific to macOS ARM64 Python 3.12." >&2
        exit 2
    fi
    if [ -z "${AIRIE_WHEELHOUSE:-}" ] || [ ! -d "$AIRIE_WHEELHOUSE" ]; then
        echo "AIRIE_OFFLINE=1 requires AIRIE_WHEELHOUSE to name a verified wheel directory." >&2
        exit 2
    fi
    "$venv/bin/python" -m pip install --no-index --find-links "$AIRIE_WHEELHOUSE" \
        --only-binary=:all: --require-hashes -r "$root/configs/mac.lock"
else
    "$venv/bin/python" -m pip install --only-binary=:all: -r "$root/configs/preflight.in"
fi
"$venv/bin/python" -m pip check
printf 'Development environment ready: %s\n' "$venv"
