#!/usr/bin/env bash
# Run a command on a private GPU-backed virtual Wayland output, inside the container.
set -euo pipefail
if [ "$#" -eq 0 ]; then
  echo "usage: .devcontainer/with-validation-display.sh command [arguments...]" >&2
  exit 2
fi
cd /workspace/rerac
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-dev}"
export WAYLAND_DISPLAY=wayland-validation
export DISPLAY=
export RC_DATA_DIR="${RC_DATA_DIR:-/game-data}"
export RC_SETTINGS_FILE="${RC_SETTINGS_FILE:-0}"
export RC_SAVE_DIR="${RC_SAVE_DIR:-0}"
export RC_CACHE="${RC_CACHE:-0}"
mkdir -p "$XDG_RUNTIME_DIR" work/gles-validation
chmod 700 "$XDG_RUNTIME_DIR"
weston_pid=
rerac_validation_log="${RERAC_VALIDATION_LOG:-/workspace/rerac/work/gles-validation/weston.log}"
mkdir -p "$(dirname -- "$rerac_validation_log")"
cleanup() {
  if [ -n "$weston_pid" ]; then
    kill "$weston_pid" 2>/dev/null || true
    wait "$weston_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT
if [ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]; then
  rerac_validation_renderer=${RERAC_VALIDATION_RENDERER:-gl}
  case "$rerac_validation_renderer" in
    gl|pixman) ;;
    *) echo 'Validation renderer must be gl or pixman.' >&2; exit 2 ;;
  esac
  rerac_validation_refresh=${RERAC_VALIDATION_REFRESH:-60000}
  case "$rerac_validation_refresh" in
    25000|30000|40000|50000|60000) ;;
    *) echo 'Validation refresh must be 25000, 30000, 40000, 50000 or 60000 millihertz.' >&2; exit 2 ;;
  esac
  weston --backend=headless --renderer="$rerac_validation_renderer" \
    --width="${RERAC_VALIDATION_WIDTH:-1280}" --height="${RERAC_VALIDATION_HEIGHT:-960}" --refresh-rate="$rerac_validation_refresh" --idle-time=0 \
    --socket="$WAYLAND_DISPLAY" --no-config \
    --log="$rerac_validation_log" &
  weston_pid=$!
  for _ in {1..100}; do
    if [ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]; then break; fi
    if ! kill -0 "$weston_pid" 2>/dev/null; then
      echo "Weston failed; inspect $rerac_validation_log" >&2
      exit 1
    fi
    sleep 0.05
  done
  if [ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]; then
    echo "Timed out waiting for the validation Wayland display" >&2
    exit 1
  fi
fi
"$@"
