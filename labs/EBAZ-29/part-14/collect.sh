#!/bin/sh
# Run on board via SSH. Read only.
D=/sys/firmware/devicetree/base
[ -r "$D/model" ] || exit 1
tr '\000' '\n' < "$D/model"
for p in /sys/bus/amba/devices/f8003000.dmac /sys/bus/platform/devices/e000a000.gpio /sys/bus/platform/devices/e0004000.i2c /sys/bus/platform/devices/e000?000.serial /sys/bus/platform/devices/f8005000.watchdog
do
 echo "=== $p"
 [ -d "$p" ] || { echo absent; continue; }
 for f in driver of_node; do [ -L "$p/$f" ] && readlink -f "$p/$f"; done
 for f in runtime_status control; do [ -r "$p/power/$f" ] && cat "$p/power/$f"; done
done
for a in serial0 serial1 serial2; do [ -r "$D/aliases/$a" ] && tr '\000' '\n' < "$D/aliases/$a"; done
for t in ttyPS0 ttyPS1; do readlink -f "/sys/class/tty/$t/device/of_node"; done
cat /proc/consoles
grep -E 'dmac|xuart|eth0' /proc/interrupts
ls -l /sys/class/watchdog/
