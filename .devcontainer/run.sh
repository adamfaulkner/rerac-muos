#!/usr/bin/env bash
# Run inside the game dev container; Cargo supplies the development library path.
set -euo pipefail
case "${1:-gl}" in
  gl|vulkan) export WGPU_BACKEND="${1:-gl}" ;;
  auto) unset WGPU_BACKEND ;;
  *) echo "usage: .devcontainer/run.sh [gl|vulkan|auto] [--release] [rerac arguments...]" >&2; exit 2 ;;
esac
if [ "$#" -gt 0 ]; then shift; fi
build_args=(--features dev)
if [ "${1:-}" = --release ]; then
  shift
  build_args=(--release)
fi
export RC_DATA_DIR="${RC_DATA_DIR:-/game-data}"
export RC_SETTINGS_FILE="${RC_SETTINGS_FILE:-0}"
export RC_SAVE_DIR="${RC_SAVE_DIR:-0}"
export RC_CACHE="${RC_CACHE:-0}"
cd /workspace/rerac
exec cargo run --locked -p rc-engine "${build_args[@]}" -- "$@"
