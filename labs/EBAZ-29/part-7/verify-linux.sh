#!/bin/sh
# Read-only checks for BusyBox on this EBAZ4205 profile
set -eu
[ "$#" -eq 1 ] || { echo "Pass the expected model as one argument"; exit 2; }
expected="$1"
dt=/sys/firmware/devicetree/base
actual=$(tr -d '\000' < "$dt/model")
printf 'model=%s\n' "$actual"
[ -n "$expected" ] && [ "$expected" = "$actual" ] || { echo MODEL_MISMATCH; exit 1; }
echo MODEL_PASS
printf 'CPU online: '; cat /sys/devices/system/cpu/online
grep '^MemTotal:' /proc/meminfo
printf 'Ethernet carrier: '; cat /sys/class/net/eth0/carrier
awk '$5=="/" {print "root", $3, $6}' /proc/self/mountinfo
printf 'PMU driver: '; readlink -f /sys/bus/platform/devices/f8891000.pmu/driver
for f in reg interrupts interrupt-parent; do
    echo "$f"
    od -An -tx1 "$dt/pmu/$f"
done
grep -Ei 'pmu|perf' /proc/interrupts || echo 'No PMU IRQ line shown'
