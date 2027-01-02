#!/bin/sh
set -eu
D=/sys/firmware/devicetree/base
P=$D/pmu@f8891000
fail(){ echo "REVIEW $*"; exit 1; }
hex(){ od -An -tx1 -v "$1" | tr -d ' \n'; }
[ -d "$D/memory@0" ] && [ ! -d "$D/memory" ] || fail memory
[ -d "$P" ] && [ ! -d "$D/pmu" ] || fail pmu
[ "$(hex "$D/memory@0/reg")" = 0000000010000000 ] || fail DDR
grep -i '00000000-0fffffff : System RAM' /proc/iomem || fail RAM
[ "$(hex "$P/reg")" = f889100000001000f889300000001000 ] || fail PMU-reg
[ "$(hex "$P/interrupts")" = 000000000000000500000004000000000000000600000004 ] || fail IRQ
[ "$(hex "$P/interrupt-parent")" = 00000003 ] || fail GIC
found=0
for x in /sys/bus/platform/devices/*; do
    [ -L "$x/of_node" ] || continue
    [ "$(readlink -f "$x/of_node")" = "$P" ] || continue
    readlink -f "$x/driver" | grep '/armv7-pmu$' || fail driver
    found=1
done
[ "$found" = 1 ] || fail of_node
grep ttyPS0 /proc/consoles || fail console
grep ' / jffs2 ' /proc/mounts || fail root
[ "$(cat /sys/class/net/eth0/carrier)" = 1 ] || fail link
[ "$(cat /sys/devices/system/cpu/online)" = 0-1 ] || fail CPUs
echo 'PASS DT-04 DT-05'
