#!/bin/sh
# Run on board with sh, or pipe into ssh -T. No device writes.
set -eu
export LC_ALL=C
dt=/sys/firmware/devicetree/base
cd "$dt/memory"
for prop in device_type name reg; do
    echo "$prop"
    od -An -tx1 "$prop"
done
od -An -tx4 reg
cat /proc/iomem
head -n 15 /proc/meminfo
free
dmesg | grep -Ei 'memory:|reserved|cma|zone ranges|machine model' || echo 'UNKNOWN dmesg'
grep -i cma /proc/meminfo || echo 'UNKNOWN CMA'
grep -m 1 KernelPageSize /proc/self/smaps || echo 'UNKNOWN page size'
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | grep -E 'CONFIG_(CMA|DMA_CMA|DEBUG_FS|PROC_PAGE_MONITOR|ARCH_KEEP_MEMBLOCK)' || echo 'UNKNOWN config'
else
    echo 'UNKNOWN config'
fi
if [ -d "$dt/reserved-memory" ]; then ls "$dt/reserved-memory"; else echo 'reserved-memory absent'; fi
if grep -qE '(^| )cma=' /proc/cmdline; then echo 'cma= present'; else echo 'cma= absent'; fi
cat /proc/mtd
grep -Eq '^mtd2: 00020000 [[:xdigit:]]+ "nand-device-tree"$' /proc/mtd || { echo 'STOP mtd2 layout'; exit 2; }
n=/dev/mtdblock2
b=/sys/firmware/fdt
for f in "$n" "$b"; do
    echo "$f"
    od -Ax -tx1 -N 72 "$f"
done
header() {
    od -An -v -tx1 -N 40 "$1" | tr -d '[:space:]'
}
[ "$(header "$n")" = d00dfeed00002b910000003800002678000000280000001100000010000000000000051900002640 ] &&
[ "$(header "$b")" = d00dfeed0000300000000048000026c0000000280000001100000010000000000000051900002678 ] ||
    { echo 'STOP different DTB layout'; exit 2; }
grep -q ' /run tmpfs ' /proc/mounts || { echo 'STOP /run is not tmpfs'; exit 2; }
work=$(mktemp -d /run/ebaz29.XXXXXX)
trap 'rm -f "$work/n" "$work/b" "$work/ns" "$work/bs"; rmdir "$work"' EXIT
extract() {
    dd if="$1" of="$work/$2" bs=1 skip="$3" count="$4"
    [ "$(wc -c < "$work/$2")" -eq "$4" ]
    sha256sum "$work/$2"
}
extract "$n" n 176 9672
extract "$b" b 248 9672
extract "$n" ns 9848 1305
extract "$b" bs 9920 1305
cmp "$work/ns" "$work/bs" || { echo 'STOP strings differ or cmp failed'; exit 2; }
echo 'cmp positions (one-based), values (octal); inspect locally'
cmp -l "$work/n" "$work/b" || [ "$?" = 1 ]
