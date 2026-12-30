#!/bin/sh
set -eu
for i in 0 1 2 3 4 5 6 7 8 9; do
    A=$((0x01234560 + i * 65536))
    printf 'ADDR=0x%08X TAG=0x%04X SET=%d OFFSET=%d\n' "$A" "$((A >> 16))" "$(((A >> 5) & 2047))" "$((A & 31))"
done
