#!/bin/sh
set -eu
A=/sys/firmware/devicetree/base/amba
S=$A/slcr@f8000000
N=/sys/class/net/eth0/device
hex(){
  data=$(od -An -v -tx1 "$2")
  printf '%s=' "$1"
  printf '%s' "$data" | tr -d '[:space:]'
  echo
}
printf 'model='; tr '\000' '\n' < "$A/../model"
printf 'bus='; tr '\000' '\n' < "$A/compatible"
hex address "$A/#address-cells"
hex size "$A/#size-cells"
hex ranges "$A/ranges"
hex gem "$A/ethernet@e000b000/reg"
hex slcr "$S/reg"
hex slcr_ranges "$S/ranges"
hex clkc "$S/clkc@100/reg"
printf 'device='; readlink -f "$N"
printf 'driver='; readlink -f "$N/driver"
printf 'node='; readlink -f "$N/of_node"
grep -i e000b000 /proc/iomem || echo 'missing iomem'
dmesg | grep -Ei 'zynq_clock_init|zynq clock' || echo 'missing dmesg'
grep -iE 'slcr|f8000000|clkc' /proc/vmallocinfo || echo 'missing vmallocinfo'
