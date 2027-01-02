#!/bin/sh
# Read-only, no MMIO. Run on board after boot.
set -eu
D=/sys/firmware/devicetree/base
G=$D/amba_pl/gpio@41200000
P=/sys/bus/platform/devices/41200000.gpio
model=$(tr -d '\000' < "$D/model")
echo "$model"
[ "$model" = 'KonSol EBAZ4205 ETH125 v1.3-test GPIO' ]
[ "$(readlink -f "$P/of_node")" = "$G" ]
hex() { od -An -tx1 -v "$1" | tr -d ' \n'; }
[ "$(hex "$G/reg")" = 4120000000010000 ]
[ "$(hex "$G/clocks")" = 000000010000000f ]
[ "$(hex "$G/xlnx,gpio-width")" = 00000002 ]
for n in amba_pl/axi_bram_ctrl@40000000 amba_pl/serial@42c00000 amba/i2c@e0004000 amba/serial@e0000000 amba/spi@e0007000
do
    [ ! -d "$D/$n" ] || { echo "Unexpected $n"; exit 1; }
done
if [ -L "$P/driver" ]; then readlink -f "$P/driver"; else echo UNBOUND; fi
echo 'PASS DT/platform only'
