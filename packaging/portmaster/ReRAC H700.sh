#!/bin/sh
# PORTMASTER: rerac_h700.zip, ReRAC H700.sh
set -u
[ "$(uname -m)" = aarch64 ] && [ -f /opt/muos/script/var/func.sh ] || exit 1
set +u
. /opt/muos/script/var/func.sh
board="$(GET_VAR device board/name)"
case "$board" in
    rg40xx-h) card=/mnt/sdcard ;;
    rg35xx-h) card=/mnt/mmc ;;
    *) printf '%s\n' 'This handheld is not supported by ReRAC H700.' >&2; exit 1 ;;
esac
case "$(realpath "$0")" in
    "$card"/*|/mnt/union/*) ;;
    *) printf 'Install ReRAC H700 on %s.\n' "$card" >&2; exit 1 ;;
esac
port="$card/ports/rerac_h700"
# Verify the selected card before running the firmware launcher.
awk -v card="$card" '$2 == card && $4 ~ /(^|,)rw(,|$)/ { mounted=1 } END { exit !mounted }' /proc/mounts || exit 1
action_file="${ACT_GO:-/tmp/act_go}"
return_action="$(cat "$action_file" 2>/dev/null)"
case "$return_action" in
    launcher|explore|collection|history|appmenu) ;;
    app) return_action=appmenu ;;
    *) return_action=explore ;;
esac
SETUP_APP rerac-launcher ""
printf '%s\n' "$return_action" > "$action_file" || exit 1

restore_brightness() {
    value="$(GET_VAR "config" "settings/general/brightness")"
    case "$value" in ''|*[!0-9]*) return ;; esac
    DISPLAY_WRITE disp0 setbl "$value"
}
trap restore_brightness EXIT
value="$(GET_VAR "config" "settings/general/brightness")"
case "$value" in
    ''|*[!0-9]*) ;;
    *) [ "$value" -ge 160 ] || DISPLAY_WRITE disp0 setbl 160 ;;
esac

/usr/bin/python3 -I -B "$port/rerac_h700.py" "$board"
exit $?
