#!/bin/sh
# muOS Ports entry. All ReRAC-owned files, saves and settings are on SD2.
. /opt/muos/script/var/func.sh
# SETUP_APP selects the application-launch branch. A Ports/content launch has
# no app_go queued, so leaving that action behind strands the frontend after
# either normal exit or a panic. Restore a menu route immediately, even if this
# wrapper is later force-killed and cannot execute its EXIT trap.
rerac_return_action="$(cat /tmp/act_go 2>/dev/null)"
case "$rerac_return_action" in
    launcher|explore|collection|history|appmenu) ;;
    app) rerac_return_action=appmenu ;;
    *) rerac_return_action=explore ;;
esac
SETUP_APP rerac-launcher ""
printf '%s\n' "$rerac_return_action" >/tmp/act_go

# The handheld screen can be too dim for game scenes at low system settings.
# Change only the live backlight, and restore the user's current muOS setting
# on exit; do not overwrite the setting itself.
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
/usr/bin/python3 -B /mnt/sdcard/rerac/port/rerac_port.py
exit $?
