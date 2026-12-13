#!/bin/sh
set -eu
exec aarch64-linux-gnu-gcc --sysroot=/opt/handheld/sysroot -mcpu=cortex-a53 \
    -Wl,-rpath-link,/opt/handheld/sysroot/lib/aarch64-linux-gnu \
    -Wl,-rpath-link,/opt/handheld/sysroot/usr/lib/aarch64-linux-gnu "$@"
