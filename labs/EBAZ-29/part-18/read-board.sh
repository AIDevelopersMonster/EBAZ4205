#!/bin/sh
set -eu
export PATH=/sbin:/usr/sbin:/bin:/usr/bin
D=/sys/firmware/devicetree/base
R=$D/amba/slcr@f8000000/rstc@200
tr '\000' '\n' < "$D/model"
tr '\000' '\n' < "$R/compatible" | grep -Fx xlnx,zynq-reset
for k in reg syscon '#reset-cells'; do echo "$k"; od -An -tx1 "$R/$k"; done
find "$D" -name resets -o -name reset-names
readlink -f /sys/bus/platform/devices/200.rstc/driver
[ "$(od -An -tx1 "$R/reg" | tr -d ' \n')" = 0000020000000048 ] || exit 2
[ "$(od -An -tx1 "$D/amba/slcr@f8000000/reg" | tr -d ' \n')" = f800000000001000 ] || exit 2
for a in 0xF8000214 0xF8000240 0xF8000244 0xF800024C 0xF8000258 0xF800025C 0xF8000900 0xF8000170 0xF8000180 0xF800700C; do
    printf '%s ' "$a"
    devmem "$a" 32
done
for k in carrier speed duplex; do printf '%s ' "$k"; cat "/sys/class/net/eth0/$k"; done
grep eth0 /proc/interrupts
