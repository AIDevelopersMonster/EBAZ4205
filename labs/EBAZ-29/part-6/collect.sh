#!/bin/sh
# Read-only inventory. No workload or MMIO writes.
uname -rm
for f in possible present online offline; do
  echo "$f"; cat "/sys/devices/system/cpu/$f"
done
for i in 0 1; do
  echo "CPU$i"
  for f in core_id physical_package_id core_siblings_list thread_siblings_list; do
    echo "$f"; cat "/sys/devices/system/cpu/cpu$i/topology/$f"
  done
done
grep Cpus_allowed /proc/self/status
grep '^cpu' /proc/stat
grep ' /run ' /proc/mounts
for cmd in awk taskset mktemp sha256sum; do command -v "$cmd" || echo "$cmd missing"; done
for d in /sys/bus/iio/devices/iio:device*; do
  [ -r "$d/name" ] && [ "$(cat "$d/name")" = xadc ] || continue
  echo "$d"
  for f in "$d"/*_raw "$d"/in_temp0_offset "$d"/in_temp0_scale "$d"/sampling_frequency; do
    [ -r "$f" ] && { echo "${f##*/}"; cat "$f"; }
  done
  grep 'f8007100.adc' /proc/interrupts
  i=0
  while [ "$i" -lt 10 ]; do cat "$d/in_temp0_raw"; i=$((i+1)); done
  grep 'f8007100.adc' /proc/interrupts
done
