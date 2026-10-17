#!/usr/bin/env bash
# Run on the host: controller devices must be selected when Podman creates it.
set -euo pipefail

usage() {
  cat <<'EOF'
usage: .devcontainer/start-play.sh [--list-controllers]

Create or start the separate, idle rerac-play container. Existing containers
and games are never replaced. Connect controllers before creating it.

RERAC_PLAY_CONTAINER  container name (default: rerac-play)
RERAC_DEV_IMAGE       image (default: localhost/rerac-dev:latest)
RERAC_GAME_DATA       host extracted data folder
                     (default: ~/.local/share/rerac/games/rac1/data)
RC_SAVE_DIR           container memory-card folder (default:
                     /workspace/rerac/work/play/memcard); 0 disables it
EOF
}

list_only=false
case "${1:-}" in
  --list-controllers) list_only=true ;;
  --help|-h) usage; exit 0 ;;
  '') ;;
  *) usage >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then usage >&2; exit 2; fi
command -v udevadm >/dev/null || { echo 'udevadm is required for host controller discovery.' >&2; exit 1; }

controller_nodes=()
controller_names=()
shopt -s nullglob
for node in /dev/input/event*; do
  [ -c "$node" ] || continue
  properties=$(udevadm info --query=property --name="$node" 2>/dev/null) || continue
  joystick=false
  model=controller
  while IFS='=' read -r key value; do
    case "$key" in
      ID_INPUT_JOYSTICK) [ "$value" != 1 ] || joystick=true ;;
      ID_MODEL) model=$value ;;
    esac
  done <<< "$properties"
  "$joystick" || continue
  # gilrs opens evdev O_RDWR, including when only reading button events.
  if [ ! -r "$node" ] || [ ! -w "$node" ]; then
    printf 'Controller %s (%s) is not readable and writable by the current user.\n' "$node" "$model" >&2
    continue
  fi
  controller_nodes+=("$node")
  controller_names+=("$model")
done
for i in "${!controller_nodes[@]}"; do
  printf 'Controller: %s (%s)\n' "${controller_nodes[$i]}" "${controller_names[$i]}"
done
if [ "${#controller_nodes[@]}" -eq 0 ]; then
  echo 'No accessible joystick evdev nodes found; connect controllers before creating the play container.' >&2
fi
if "$list_only"; then exit 0; fi

command -v podman >/dev/null || { echo 'Podman is required.' >&2; exit 1; }
rerac_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
container=${RERAC_PLAY_CONTAINER:-rerac-play}
image=${RERAC_DEV_IMAGE:-localhost/rerac-dev:latest}
data=${RERAC_GAME_DATA:-$HOME/.local/share/rerac/games/rac1/data}
play_save_dir=${RC_SAVE_DIR-/workspace/rerac/work/play/memcard}
if [ "$container" = rerac-dev ]; then
  echo 'Use a separate play container name; rerac-dev is left untouched.' >&2
  exit 2
fi
controller_list=$(IFS=,; printf '%s' "${controller_nodes[*]}")
if podman container exists "$container"; then
  role=$(podman inspect --format '{{ index .Config.Labels "io.rerac.role" }}' "$container")
  workspace=$(podman inspect --format '{{ index .Config.Labels "io.rerac.workspace" }}' "$container")
  previous=$(podman inspect --format '{{ index .Config.Labels "io.rerac.controllers" }}' "$container")
  if [ "$role" != play ] || [ "$workspace" != "$rerac_root" ]; then
    printf 'Container %s already exists and is left untouched; choose RERAC_PLAY_CONTAINER with another name.\n' "$container" >&2
    exit 1
  fi
  if [ "$previous" != "$controller_list" ]; then
    printf 'Controller nodes changed since %s was created. Close its game, then explicitly stop/remove that play container and run this helper again.\n' "$container" >&2
    exit 1
  fi
  if [ "$(podman inspect --format '{{.State.Running}}' "$container")" != true ]; then
    podman start "$container" >/dev/null
  fi
else
  [ -d "$data" ] || { printf 'Extracted game folder does not exist: %s\n' "$data" >&2; exit 1; }
  [ -d /run/udev/data ] || { echo '/run/udev/data is required for controller classification.' >&2; exit 1; }
  [ -n "${DISPLAY:-}" ] && [ -d /tmp/.X11-unix ] || { echo 'This play helper requires a host X11/Xwayland DISPLAY and socket.' >&2; exit 1; }
  podman image exists "$image" || { printf 'Build %s with the documented dev-container Dockerfile first.\n' "$image" >&2; exit 1; }
  args=(run -d --name "$container"
    --label io.rerac.role=play --label "io.rerac.workspace=$rerac_root" --label "io.rerac.controllers=$controller_list"
    --userns keep-id --user "$(id -u):$(id -g)" --group-add keep-groups
    --device /dev/dri --security-opt label=disable
    -v "$rerac_root:/workspace/rerac" -v rerac-cargo:/home/dev/.cargo
    -v "$data:/game-data:ro" -v /tmp/.X11-unix:/tmp/.X11-unix:ro
    -v /run/udev/data:/run/udev/data:ro
    -e "DISPLAY=$DISPLAY" -e RC_DATA_DIR=/game-data
    -e RC_SETTINGS_FILE=0 -e "RC_SAVE_DIR=$play_save_dir" -e RC_CACHE=0
    --workdir /workspace/rerac)
  for node in "${controller_nodes[@]}"; do args+=(--device "$node:$node:rw"); done
  if [ -n "${XAUTHORITY:-}" ] && [ -r "$XAUTHORITY" ]; then
    args+=(-v "$XAUTHORITY:/tmp/rerac-Xauthority:ro" -e XAUTHORITY=/tmp/rerac-Xauthority)
  fi
  podman "${args[@]}" "$image" sleep infinity >/dev/null
fi
printf 'Play container ready: %s\n' "$container"
printf 'Launch: RC_SAVE_DIR=%q RERAC_PLAY_CONTAINER=%q %q gl\n' "$play_save_dir" "$container" "$rerac_root/.devcontainer/play.sh"
