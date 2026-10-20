#!/usr/bin/env bash
# Native-kernel namespace contract lab, rootless and separate from user games.
set -euo pipefail
rerac_bridge_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
rerac_bridge_name=${RERAC_HANDHELD_BRIDGE_CONTAINER:-rerac-handheld-bridge-lab}
rerac_bridge_image=${RERAC_HANDHELD_IMAGE:-localhost/rerac-handheld:bringup-2601.0-device}
rerac_bridge_image_id=$(podman image inspect --format '{{.Id}}' "$rerac_bridge_image")
[[ $(podman info --format '{{.Host.Security.Rootless}}') == true ]] || {
    echo 'The bridge lab requires rootless Podman.' >&2
    exit 1
}
if podman container exists "$rerac_bridge_name"; then
    [[ $(podman inspect --format '{{.Image}}' "$rerac_bridge_name") == "$rerac_bridge_image_id" ]] || {
        echo 'Existing bridge lab uses another image; choose a new container name.' >&2; exit 1;
    }
    rerac_bridge_mount=$(podman inspect --format '{{range .Mounts}}{{if eq .Destination "/workspace/rerac"}}{{.Source}} {{.RW}}{{end}}{{end}}' "$rerac_bridge_name")
    [[ $rerac_bridge_mount == "$rerac_bridge_root false" ]] || {
        echo 'Existing bridge lab has another checkout or writable source; choose a new name.' >&2; exit 1;
    }
    [[ $(podman inspect --format '{{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}} {{.Config.User}}' "$rerac_bridge_name") == 'none true 0' ]] || {
        echo 'Existing bridge lab isolation differs; choose a new name.' >&2; exit 1;
    }
    [[ $(podman inspect --format '{{.HostConfig.Privileged}} {{json .HostConfig.Devices}} {{.HostConfig.PidMode}} {{json .HostConfig.CapAdd}}' "$rerac_bridge_name") == 'false [] private ["CAP_SYS_ADMIN"]' ]] || {
        echo 'Existing bridge lab has different capabilities, devices or PID isolation; choose a new name.' >&2; exit 1;
    }
    if [[ $(podman inspect --format '{{.State.Running}}' "$rerac_bridge_name") != true ]]; then
        podman start "$rerac_bridge_name" >/dev/null
    fi
    echo "$rerac_bridge_name ready (existing container preserved)"
    exit 0
fi
mkdir -p "$rerac_bridge_root/work/handheld"
rerac_bridge_mounts=(-v "$rerac_bridge_root:/workspace/rerac:ro" -v "$rerac_bridge_root/work/handheld:/workspace/rerac/work/handheld")
if [[ -n ${RERAC_HANDHELD_ROOTFS:-} ]]; then
    [[ -d $RERAC_HANDHELD_ROOTFS ]] || { echo 'Missing target runtime tree.' >&2; exit 1; }
    rerac_bridge_mounts+=(-v "$RERAC_HANDHELD_ROOTFS:/runtime:ro")
fi
if [[ -n ${RERAC_GAME_DATA:-} ]]; then
    [[ -d $RERAC_GAME_DATA ]] || { echo 'Missing fixture data.' >&2; exit 1; }
    rerac_bridge_mounts+=(-v "$RERAC_GAME_DATA:/game-data:ro")
fi
podman run -d --name "$rerac_bridge_name" --user 0 --network none --read-only \
    --cap-add SYS_ADMIN --security-opt seccomp=unconfined --security-opt label=disable \
    --tmpfs /tmp:rw,nodev,nosuid,size=64m "${rerac_bridge_mounts[@]}" \
    -v rerac-handheld-cargo:/home/dev/.cargo \
    -v rerac-handheld-bridge-target:/home/dev/target-handheld \
    -e RERAC_HANDHELD_IMAGE_ID="$rerac_bridge_image_id" \
    "$rerac_bridge_image_id" sleep infinity
