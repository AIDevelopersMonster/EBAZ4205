#!/bin/sh
set -eu
PATH=/usr/sbin:/sbin:/usr/bin:/bin
export PATH
D=/sys/firmware/devicetree/base
S=$D/amba/slcr@f8000000
[ -d "$S" ] || { echo 'Missing SLCR' >&2; exit 1; }
echo SLCR17
echo "HOST $(cat /proc/sys/kernel/hostname)"
echo "KERNEL $(uname -r)"
hex(){
    bytes=$(od -An -v -tx1 "$1") || exit 1
    printf '%s' "$bytes" | tr -d '[:space:]'
}
echo "MODEL $(hex "$D/model")"
for d in "$S" "$S"/*; do
    [ -d "$d" ] || continue
    echo "NODE ${d##*/}"
    for k in compatible reg phandle linux,phandle syscon ranges '#address-cells' '#size-cells' status; do
        if [ -f "$d/$k" ]; then
            value=$(hex "$d/$k")
            echo "PROP $k $value"
        fi
    done
done
for p in /sys/bus/platform/devices/*; do
    [ -L "$p/of_node" ] || continue
    n=$(readlink -f "$p/of_node") || continue
    case "$n" in
        "$S"|"$S"/*)
            driver=UNBOUND
            if [ -L "$p/driver" ]; then
                link=$(readlink "$p/driver")
                driver=${link##*/}
            fi
            echo "BIND ${n##*/} ${p##*/} $driver";;
    esac
done
if [ -r /proc/vmallocinfo ]; then
    grep -i 'phys=\(0x\)\?f8000000' /proc/vmallocinfo || :
fi
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | grep -E '^(# )?CONFIG_(DEBUG_FS|REGMAP|REGMAP_MMIO|MFD_SYSCON)(=| )' || :
fi
echo SLCR17_END
