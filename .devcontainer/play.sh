#!/usr/bin/env bash
# Normal play uses a workspace-backed card, independently of dev/test isolation.
set -euo pipefail

backend=${1:-gl}
case "$backend" in
  gl|vulkan|auto) ;;
  --help|-h)
    cat <<'EOF'
usage: .devcontainer/play.sh [gl|vulkan|auto] [rerac arguments...]

Start/reuse the separate controller-ready play container and run the release
build with a persistent memory card in host work/play/memcard.
RC_SAVE_DIR overrides the container save folder; explicit 0 or empty disables it.
RC_NOVSYNC defaults to 1. Mesa GL and GLES version overrides pass through when supplied.
Save timestamps use host TZ, or the host's /etc/localtime zoneinfo symlink.
EOF
    exit 0 ;;
  *) echo 'usage: .devcontainer/play.sh [gl|vulkan|auto] [rerac arguments...]' >&2; exit 2 ;;
esac
if [ "$#" -gt 0 ]; then shift; fi

rerac_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
container=${RERAC_PLAY_CONTAINER:-rerac-play}
play_save_dir=${RC_SAVE_DIR-/workspace/rerac/work/play/memcard}
RC_SAVE_DIR="$play_save_dir" "$rerac_root/.devcontainer/start-play.sh"

exec_args=(exec)
if [ -t 0 ]; then exec_args+=(-i); fi
if [ -t 0 ] && [ -t 1 ]; then exec_args+=(-t); fi
# The exec override also enables a card in existing containers created with 0.
exec_args+=(-e "RC_SAVE_DIR=$play_save_dir" -e "RC_NOVSYNC=${RC_NOVSYNC-1}")
if [ "${TZ+x}" ]; then
  exec_args+=(-e "TZ=$TZ")
else
  play_zone_file=$(readlink -f /etc/localtime 2>/dev/null || true)
  case "$play_zone_file" in
    */zoneinfo/*) exec_args+=(-e "TZ=${play_zone_file#*/zoneinfo/}") ;;
  esac
fi
if [ "${MESA_GL_VERSION_OVERRIDE+x}" ]; then
  exec_args+=(-e "MESA_GL_VERSION_OVERRIDE=$MESA_GL_VERSION_OVERRIDE")
fi
if [ "${MESA_GLES_VERSION_OVERRIDE+x}" ]; then
  exec_args+=(-e "MESA_GLES_VERSION_OVERRIDE=$MESA_GLES_VERSION_OVERRIDE")
fi
exec podman "${exec_args[@]}" "$container" .devcontainer/run.sh "$backend" --release "$@"
