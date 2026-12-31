#!/bin/sh
# BusyBox ash. Read-only. Run on the board.
set -eu
D=${DT_ROOT:-/sys/firmware/devicetree/base}
R=$D/regulator-vccpint
check(){
 actual=$(od -An -tx1 -v "$1" | tr -d '[:space:]')
 [ "$actual" = "$2" ] || { echo "FAIL $1: $actual expected $2"; exit 1; }
 echo "OK $1"
}
strhex(){ printf '%s\000' "$@" | od -An -tx1 -v | tr -d '[:space:]'; }
case ${1:-v1.2} in
v1.1) R=$D/fixedregulator@0; compat=$(strhex ebang,ebaz4205 xlnx,zynq-7000);;
v1.2) test ! -d "$D/fixedregulator@0"; compat=$(strhex ebang,ebaz4205 xlnx,zynq-7000);;
*) exit 2;;
esac
check "$D/model" "$(strhex "KonSol EBAZ4205 ETH125 ${1:-v1.2}")"
check "$D/compatible" "$compat"
check "$R/compatible" "$(strhex regulator-fixed)"
check "$R/regulator-name" "$(strhex VCCPINT)"
check "$R/phandle" 00000002
check "$D/cpus/cpu@0/cpu0-supply" 00000002
for k in min max; do check "$R/regulator-$k-microvolt" 000f4240; done
for k in always boot; do test -f "$R/regulator-$k-on"; check "$R/regulator-$k-on" ""; done
DEV=${PLATFORM_ROOT:-/sys/bus/platform/devices}/${R##*/}
test "$(readlink -f "$DEV/of_node")" = "$(readlink -f "$R")"
test "$(basename "$(readlink -f "$DEV/driver")")" = reg-fixed-voltage
for f in "${REG_ROOT:-/sys/class/regulator}"/regulator.*/name; do
 if [ -f "$f" ] && [ "$(cat "$f")" = VCCPINT ]; then echo "PASS ${1:-v1.2} VCCPINT $f"; exit 0; fi
done
echo "FAIL VCCPINT missing"; exit 1
