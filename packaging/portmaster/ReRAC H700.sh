#!/bin/sh
# PORTMASTER: rerac_h700.zip, ReRAC H700.sh
set -u
port=/mnt/sdcard/ports/rerac_h700
case "$(realpath "$0")" in
    /mnt/sdcard/*|/mnt/union/*) ;;
    *) printf '%s\n' 'ReRAC H700 requires PortMaster and the game on SD2.' >&2; exit 1 ;;
esac
[ "$(uname -m)" = aarch64 ] && [ -f /opt/muos/script/var/func.sh ] || exit 1
# Verify SD2 before doing any work through the firmware launcher.
awk '$2 == "/mnt/sdcard" && $4 ~ /(^|,)rw(,|$)/ { mounted=1 } END { exit !mounted }' /proc/mounts || exit 1
set +u
. /opt/muos/script/var/func.sh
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

/usr/bin/python3 -I -B "$port/rerac_h700.py" "$(GET_VAR device board/name)"
exit $?
