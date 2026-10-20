#!/bin/sh
# Generic Debian guest bootstrap. Never invoke the firmware's board init scripts.
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
fail() {
    echo "RERAC_VM_BOOT_FAILED: $*"
    poweroff -f
    while :; do sleep 1; done
}
mkdir -p /proc /sys /dev /target
mount -t proc proc /proc || fail proc
mount -t sysfs sysfs /sys || fail sysfs
mount -t devtmpfs devtmpfs /dev || fail devtmpfs
mkdir -p /dev/shm
. /rerac-modules.sh
mount -t ext4 /dev/vda /target || fail root
mkdir -p /target/lab /target/dev/shm /target/tmp /target/run
mount -t 9p -o trans=virtio,version=9p2000.L,msize=262144 lab /target/lab || fail lab
mount --bind /dev /target/dev || fail dev
mount -t tmpfs -o size=8m tmpfs /target/dev/shm || fail shm
mount -t proc proc /target/proc || fail target-proc
mount -t sysfs sysfs /target/sys || fail target-sys
mount -t tmpfs -o size=8m tmpfs /target/run || fail run
mount -t tmpfs -o size=32m tmpfs /target/tmp || fail tmp
if [ -f /target/lab/game-fixture.json ]; then
    mkdir -p /target/game-data
    mount -t 9p -o ro,trans=virtio,version=9p2000.L,msize=262144 fixtures /target/game-data || fail fixtures
fi
if [ -f /target/lab/vfat-request.json ]; then
    mkdir -p /target/mnt/sdcard
    mount -t vfat -o rw,noatime /dev/vdb /target/mnt/sdcard || fail sd2-vfat
fi
echo RERAC_VM_USERSPACE_BEGIN
chroot /target /usr/bin/python3 -B /lab/vm_controller.py
status=$?
echo "RERAC_VM_USERSPACE_EXIT=$status"
sync
if [ -f /target/lab/game-fixture.json ]; then
    umount /target/game-data || fail unmount-fixtures
    echo RERAC_VM_FIXTURES_CLEAN_UNMOUNT
fi
if [ -f /target/lab/vfat-request.json ]; then
    umount /target/mnt/sdcard || fail unmount-sd2-vfat
    echo RERAC_VM_SD2_CLEAN_UNMOUNT
fi
umount /target/lab || fail unmount-lab
umount /target/tmp || fail unmount-tmp
umount /target/run || fail unmount-run
umount /target/sys || fail unmount-sys
umount /target/proc || fail unmount-proc
umount /target/dev/shm || fail unmount-shm
umount /target/dev || fail unmount-dev
umount /target || fail unmount-root
echo RERAC_VM_CLEAN_UNMOUNT
poweroff -f
while :; do sleep 1; done
