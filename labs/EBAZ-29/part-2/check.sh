#!/bin/sh
# Usage: sh check.sh [fixture-root]
set -eu
root=${1:-}
dt=$root/sys/firmware/devicetree/base
[ -d "$dt/aliases" ] || { echo "UNKNOWN: aliases unavailable" >&2; exit 2; }
rc=0
printf 'alias\tpath\tclass\tof_node\tdriver\tresult\n'
while read -r key want class driver; do
    dev=$root/sys/class/$class/device
    got=-
    node=-
    drv=-
    if [ -r "$dt/aliases/$key" ]; then
        got=$(tr -d '\000' < "$dt/aliases/$key") || got=-
    fi
    if [ -d "$dev/of_node" ]; then
        full=$(readlink -f "$dev/of_node") || full=-
        node=${full#"$dt"}
    fi
    if [ -d "$dev/driver" ]; then
        full=$(readlink -f "$dev/driver") || full=-
        drv=${full##*/}
    fi
    result=MATCH
    if [ "$got" = - ] || [ "$node" = - ] || [ "$drv" = - ]; then
        result=UNKNOWN
        rc=2
    elif [ "$got" != "$want" ] || [ "$node" != "$want" ] || [ "$drv" != "$driver" ]; then
        result=DIFFERENCE
        [ "$rc" = 2 ] || rc=1
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$key" "$got" "$class" "$node" "$drv" "$result"
done <<'MAP'
ethernet0 /amba/ethernet@e000b000 net/eth0 macb
serial0 /amba/serial@e0001000 tty/ttyPS0 xuartps
serial1 /amba/serial@e0000000 tty/ttyPS1 xuartps
serial2 /amba_pl/serial@42c00000 tty/ttyUL2 uartlite
spi0 /amba/spi@e0007000 spi_master/spi0 cdns-spi
MAP
exit "$rc"
