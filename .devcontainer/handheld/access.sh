#!/usr/bin/env bash
# Host-side remote observation only; no host Cargo invocation or dependency installation.
set -euo pipefail
if [[ ${1:-} != inventory && ${1:-} != fetch-runtime ]]; then
    echo 'usage: .devcontainer/handheld/access.sh inventory|fetch-runtime [--profile PATH]' >&2
    exit 2
fi
rerac_handheld_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
exec python3 -B "$rerac_handheld_root/tools/handheld/src/main.py" "$@"
