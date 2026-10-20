#!/bin/sh
# Target .pc files only: do not inherit host pkg-config directories.
set -eu
export PKG_CONFIG_SYSROOT_DIR=/opt/handheld/sysroot
export PKG_CONFIG_LIBDIR=/opt/handheld/sysroot/usr/lib/aarch64-linux-gnu/pkgconfig:/opt/handheld/sysroot/usr/share/pkgconfig
unset PKG_CONFIG_PATH
exec pkg-config "$@"
