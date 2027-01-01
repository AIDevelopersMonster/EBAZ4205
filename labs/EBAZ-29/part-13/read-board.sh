#!/bin/sh
set -eu
PATH=/sbin:/usr/sbin:/bin:/usr/bin
export PATH
D=/sys/firmware/devicetree/base
C=$D/amba/slcr@f8000000/clkc@100
E=$D/amba/ethernet@e000b000
test -r "$C/compatible" && tr '\000' '\n' < "$C/compatible" | grep -qx 'xlnx,ps7-clkc' || exit 1
uname -r
for f in "$D/model" "$C/compatible" "$E/compatible" "$E/phy-mode" "$E/clock-names"; do
  echo "$f"
  tr '\000' '\n' < "$f"
done
tr '\000' '\n' < "$C/clock-output-names" | awk '{print NR-1,$0}'
for f in "$C/ps-clk-frequency" "$C/fclk-enable" "$D/cpus/cpu@0/clocks" "$D/cpus/cpu@0/operating-points" "$E/clocks"; do
  echo "$f"
  od -An -v -tx1 "$f"
done
for a in 0xF8000100 0xF8000104 0xF8000108 0xF800010C 0xF8000120 0xF8000124 0xF8000128 0xF800012C 0xF8000138 0xF8000140 0xF8000170 0xF8000180 0xF8000190 0xF80001A0 0xF80001C4; do
  v=$(devmem "$a" 32)
  echo "$a $v"
done
dmesg | grep -i zynq_clock_init || :
if test -r /proc/config.gz; then zcat /proc/config.gz | grep -E 'CPU_FREQ|CPUFREQ|COMMON_CLK|PM_OPP' || :; fi
ls -ld /sys/devices/system/cpu/cpu0/cpufreq || :
readlink -f /sys/class/net/eth0/device/driver || :
grep eth0 /proc/interrupts || :
for f in carrier speed duplex statistics/rx_packets statistics/tx_packets; do
  echo "$f"
  cat "/sys/class/net/eth0/$f" || :
done
