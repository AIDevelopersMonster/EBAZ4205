#!/bin/sh
# BusyBox, read only. stdout is a TSV stream.
set -eu
export LC_ALL=C
dt=/sys/firmware/devicetree/base
cpu=/sys/devices/system/cpu
emit() { printf '%s\t%s\n' "$1" "$2"; }
hex() {
    test -r "$dt/$1"
    emit "$1" "$(od -An -v -tx1 "$dt/$1" | tr -d '[:space:]')"
}
hex 'cpus/#address-cells'
hex 'cpus/#size-cells'
for i in 0 1; do
    for p in compatible device_type reg clocks; do hex "cpus/cpu@$i/$p"; done
done
for p in operating-points cpu0-supply clock-latency; do hex "cpus/cpu@0/$p"; done
for p in phandle '#clock-cells' clock-output-names ps-clk-frequency; do
    hex "amba/slcr@f8000000/clkc@100/$p"
done
hex amba/timer@f8f00200/clocks
for p in phandle regulator-name regulator-min-microvolt regulator-max-microvolt regulator-boot-on regulator-always-on; do
    hex "fixedregulator@0/$p"
done
for p in possible present online offline; do
    v=$(cat "$cpu/$p")
    emit "$p" "$v"
done
emit parts "$(awk '/^CPU part/{print $NF}' /proc/cpuinfo | tr '\n' ',' )"
emit clocksource "$(cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
emit VCCPINT "$(cat /sys/class/regulator/regulator.*/name | grep -x VCCPINT)"
for k in CPU_FREQ CPUFREQ_DT HZ; do
    line=$(zcat /proc/config.gz | grep -E "^(CONFIG_$k=|# CONFIG_$k is not set$)")
    emit "$k" "$line"
done
test -d "$cpu/cpufreq"
emit policies "$(ls -A "$cpu/cpufreq" | tr '\n' ',')"
test -d /sys/bus/platform/devices/cpufreq-dt.0
if test -L /sys/bus/platform/devices/cpufreq-dt.0/driver; then emit binding bound; else emit binding unbound; fi
