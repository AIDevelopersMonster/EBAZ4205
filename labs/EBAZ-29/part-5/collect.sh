#!/bin/sh
# Only for the documented Zynq-7010 board. No MMIO writes.
set -eu
export LC_ALL=C
D=/sys/firmware/devicetree/base/amba/cache-controller@f8f02000
hex() {
    bytes=$(od -An -v -tx1 "$D/$1") || return 1
    printf '%s' "$bytes" | tr -d '[:space:]'
}
test "$(hex compatible)" = 61726d2c706c3331302d636163686500 || exit 2
test "$(hex reg)" = f8f0200000001000 || exit 2
for k in compatible reg cache-level cache-unified arm,data-latency arm,tag-latency interrupts; do
    value=$(hex "$k")
    printf '%s=%s\n' "$k" "$value"
done
case "$#" in
0) exit 0 ;;
1) test "$1" = --registers || exit 2 ;;
*) exit 2 ;;
esac
for addr in 0xF8F02000 0xF8F02004 0xF8F02100 0xF8F02104 0xF8F02108 0xF8F0210C 0xF8F00000 0xF8F00004; do
    val=$(devmem "$addr" 32)
    test -n "$val"
    printf '%s=%s\n' "$addr" "$val"
done
