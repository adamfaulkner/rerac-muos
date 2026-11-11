#!/bin/sh
# muOS Ports entry. All ReRAC-owned files, saves and settings are on SD2.
. /opt/muos/script/var/func.sh
SETUP_APP rerac-launcher ""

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
