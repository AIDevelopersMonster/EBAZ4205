#!/bin/sh
set -eu
cd "$(dirname "$0")"
CC=${CC:-gcc}
"$CC" -std=c11 -O2 -Wall -Wextra -Wpedantic -Werror -o /tmp/ebaz28_gpio_reg_native "ebaz28_gpio_reg.c"
/tmp/ebaz28_gpio_reg_native --self-test
for v in 0 1 2 3; do
    /tmp/ebaz28_gpio_reg_native --plan "$v" | grep -q 'EBAZ28_MMIO_PLAN_PASS'
done
if /tmp/ebaz28_gpio_reg_native --execute 3 >/dev/null 2>&1; then
    echo 'FAIL: dangerous execution without confirmation was accepted' >&2
    exit 1
fi
if /tmp/ebaz28_gpio_reg_native --plan 4 >/dev/null 2>&1; then
    echo 'FAIL: invalid value was accepted' >&2
    exit 1
fi
echo 'EBAZ28_MMIO_OFFLINE_TESTS_PASS (NO HARDWARE ACCESSED)'
