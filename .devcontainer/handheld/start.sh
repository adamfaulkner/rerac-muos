#!/usr/bin/env bash
# Dedicated rootless builder/lab. Never replaces existing containers or volumes.
set -euo pipefail
rerac_handheld_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
rerac_handheld_name=${RERAC_HANDHELD_CONTAINER:-rerac-handheld}
rerac_handheld_image=${RERAC_HANDHELD_IMAGE:-localhost/rerac-handheld:bringup-2601.0}
rerac_handheld_data=${RERAC_GAME_DATA:-$HOME/.local/share/rerac/games/rac1/data}
rerac_handheld_image_id=$(podman image inspect --format '{{.Id}}' "$rerac_handheld_image")
if podman container exists "$rerac_handheld_name"; then
    rerac_handheld_existing=$(podman inspect --format '{{.Image}}' "$rerac_handheld_name")
    if [[ $rerac_handheld_existing != "$rerac_handheld_image_id" ]]; then
        echo "Existing $rerac_handheld_name uses another image; choose a new RERAC_HANDHELD_CONTAINER name." >&2
        exit 1
    fi
    rerac_handheld_workspace=$(podman inspect --format '{{range .Mounts}}{{if eq .Destination "/workspace/rerac"}}{{.Source}}{{end}}{{end}}' "$rerac_handheld_name")
    if [[ $rerac_handheld_workspace != "$rerac_handheld_root" ]]; then
        echo "Existing $rerac_handheld_name belongs to another checkout; choose a new container name." >&2
        exit 1
    fi
    if [[ -n ${RERAC_HANDHELD_ROOTFS:-} ]]; then
        rerac_handheld_existing_rootfs=$(podman inspect --format '{{range .Mounts}}{{if eq .Destination "/runtime"}}{{.Source}}{{end}}{{end}}' "$rerac_handheld_name")
        if [[ $rerac_handheld_existing_rootfs != "$RERAC_HANDHELD_ROOTFS" ]]; then
            echo 'Existing container has a different runtime mount; choose a new container name.' >&2
            exit 1
        fi
    fi
    if [[ $(podman inspect --format '{{.State.Running}}' "$rerac_handheld_name") != true ]]; then
        podman start "$rerac_handheld_name" >/dev/null
    fi
    echo "$rerac_handheld_name ready (existing container preserved)"
    exit 0
fi
[[ -d $rerac_handheld_data ]] || { echo "Missing data directory: $rerac_handheld_data" >&2; exit 1; }
rerac_handheld_mounts=(-v "$rerac_handheld_root:/workspace/rerac" -v "$rerac_handheld_data:/game-data:ro")
if [[ ${RERAC_HANDHELD_SOURCE_READONLY:-0} == 1 ]]; then
    mkdir -p "$rerac_handheld_root/work/handheld"
    rerac_handheld_mounts=(-v "$rerac_handheld_root:/workspace/rerac:ro" \
        -v "$rerac_handheld_root/work/handheld:/workspace/rerac/work/handheld" \
        -v "$rerac_handheld_data:/game-data:ro")
fi
if [[ -n ${RERAC_HANDHELD_FIRMWARE_IMAGE:-} ]]; then
    [[ -f $RERAC_HANDHELD_FIRMWARE_IMAGE ]] || { echo 'Firmware image does not exist' >&2; exit 1; }
    rerac_handheld_mounts+=(-v "$RERAC_HANDHELD_FIRMWARE_IMAGE:/input/firmware.img:ro")
fi
if [[ -n ${RERAC_HANDHELD_ROOTFS:-} ]]; then
    [[ -d $RERAC_HANDHELD_ROOTFS ]] || { echo 'Runtime rootfs does not exist' >&2; exit 1; }
    rerac_handheld_mounts+=(-v "$RERAC_HANDHELD_ROOTFS:/runtime:ro")
fi
podman run -d --name "$rerac_handheld_name" \
    --userns keep-id --user "$(id -u):$(id -g)" --security-opt label=disable \
    "${rerac_handheld_mounts[@]}" \
    -v rerac-handheld-cargo:/home/dev/.cargo \
    -v rerac-handheld-target:/home/dev/target-handheld \
    -e RC_EXTRACTED=/game-data -e RC_DATA_DIR=/game-data \
    -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
    -e RERAC_HANDHELD_IMAGE_ID="$rerac_handheld_image_id" \
    "$rerac_handheld_image_id" sleep infinity
