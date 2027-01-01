#!/bin/sh
# Invoked by ebaz_gic.py with mode=read or mode=test
set -eu
fail(){ echo "$*" >&2; exit 1; }
D=/sys/firmware/devicetree/base
A=$D/amba
G=$A/interrupt-controller@f8f01000
N=$A/ethernet@e000b000
hex(){
    bytes=$(od -An -v -tx1 "$1") || fail "$1"
    printf '%s' "$bytes" | tr -d '[:space:]'
}
[ "$(hex "$G/compatible")" = 61726d2c636f727465782d61392d67696300 ] || fail GIC
[ "$(hex "$G/reg")" = f8f0100000001000f8f0010000000100 ] || fail REG
[ "$(hex "$G/#interrupt-cells")" = 00000003 ] || fail CELLS
[ -f "$A/ranges" ] && [ ! -s "$A/ranges" ] || fail RANGES
parent=$A/interrupt-parent
if [ -f "$N/interrupt-parent" ]; then parent=$N/interrupt-parent; fi
[ "$(hex "$parent")" = "$(hex "$G/phandle")" ] || fail PARENT
[ "$(hex "$N/interrupts")" = 000000000000001600000004 ] || fail SPI22
[ "$(readlink -f /sys/class/net/eth0/device/of_node)" = "$N" ] || fail ETH0
[ "$(cat /sys/devices/system/cpu/online)" = 0-1 ] || fail CPU
irq=$(awk '$4=="GIC-0" && $5==54 && $6=="Level" && $7=="eth0" {sub(/:$/,"",$1); print $1}' /proc/interrupts)
case "$irq" in ''|*[!0-9]*) fail IRQ;; esac
F=/proc/irq/$irq/smp_affinity
old=$(cat "$F")
echo "DIAG uid=$(id -u) original_devmem=$(command -v devmem || echo missing)"
PATH=/usr/sbin:/sbin:/usr/bin:/bin:/usr/local/sbin:/usr/local/bin
export PATH
if command -v devmem >/dev/null; then
    echo "DIAG reader=$(command -v devmem)"
    mmio(){ devmem "$1" 32; }
elif command -v busybox >/dev/null; then
    echo "DIAG reader=busybox_devmem"
    mmio(){ busybox devmem "$1" 32; }
else
    mmio(){ echo "devmem and busybox missing"; return 1; }
fi
readreg(){
    if out=$(mmio "$1" 2>&1 </dev/null); then
        val=$(printf '%s' "$out" | awk '/^0[xX][0-9a-fA-F]+$/ && length($0)==10 {print "0x" substr($0,3)}')
        if [ "${#val}" = 10 ]; then return 0; fi
        rc=invalid
    else
        rc=$?
    fi
    echo "DIAG addr=$1 rc=$rc detail=$(printf '%s' "$out" | tr -d '\r\n' | cut -c1-240)"
    val=NA
}
snap(){
    mask=$(cat "$F")
    readreg 0xF8F01834
    v=$val
    echo "FRAME $1 $irq $mask $v"
    cat /proc/interrupts
    echo END
}
readreg 0xF8F01004
typer=$val
echo "TYPER $typer"
snap BEFORE
if [ "$mode" = test ]; then
    [ "$typer" != NA ] && [ "$old" = 3 ] && [ "$v" != NA ] && [ $(((v >> 16) & 255)) = 1 ] || fail BASELINE
    restore(){
        echo "$old" > "$F" && [ "$(cat "$F")" = "$old" ]
    }
    trap 'restore || echo RESTORE_FAILED >&2' EXIT
    trap 'exit 1' HUP INT TERM
    echo 2 > "$F"
    sleep 1
    snap CPU1
    [ "$mask" = 2 ] && [ "$v" != NA ] && [ $(((v >> 16) & 255)) = 2 ] || fail TARGET
    # SSH output produces traffic. No external ping host required.
    for i in 1 2 3 4 5; do
        echo "SSH sample $i"
        sleep 1
    done
    snap AFTER
    restore || fail RESTORE
    trap - EXIT HUP INT TERM
    sleep 1
    snap RESTORED
fi
