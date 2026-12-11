#!/bin/sh
# EBAZ-19: export only the underlying JFFS2 root mount, excluding submounts.
# Executed as: ssh ... root@board 'sh -s' < 01_export_rootfs_readonly.sh > rootfs_live.tar
# All diagnostics go to stderr. ONLY tar data may go to stdout.
set -eu
PATH=/sbin:/usr/sbin:/bin:/usr/bin
TARGET=/run/ebaz19-rootview

if ! grep -q ' / jffs2 ' /proc/mounts; then
    echo 'EBAZ19_ABORT: root is not identified as JFFS2' >&2
    exit 21
fi
if ! awk '$2=="/run" && ($3=="tmpfs" || $3=="ramfs") {ok=1} END {exit !ok}' /proc/mounts; then
    echo 'EBAZ19_ABORT: /run is not mounted as RAM filesystem; no persistent staging permitted' >&2
    exit 22
fi
if [ -e "$TARGET" ]; then
    echo 'EBAZ19_ABORT: temporary mountpoint already exists' >&2
    exit 23
fi
mkdir -p "$TARGET"
cleanup() {
    cd / || :
    if grep -q " $TARGET " /proc/mounts; then
        umount "$TARGET" || echo 'EBAZ19_WARNING: failed to unmount temporary root view' >&2
    fi
    rmdir "$TARGET" 2>/dev/null || :
}
trap cleanup 0
trap 'exit 130' 1 2 3 15
mount --bind / "$TARGET"

for rel in etc/network/interfaces etc/rcS.d/S95cgminer.sh etc/rc5.d/S05eth-autoneg etc/default/dropbear etc/dropbear/dropbear_ecdsa_host_key home/root/.ssh/authorized_keys sbin/init; do
    if [ ! -e "$TARGET/$rel" ]; then
        echo "EBAZ19_ABORT: essential file missing from underlying JFFS2: $rel" >&2
        exit 24
    fi
done
printf '%s\n' 'EBAZ19_EXPORT_START: underlying NAND root, not /proc /sys /run overlays' >&2
cd "$TARGET"
tar -cf - .
printf '%s\n' 'EBAZ19_EXPORT_STREAM_COMPLETE' >&2
