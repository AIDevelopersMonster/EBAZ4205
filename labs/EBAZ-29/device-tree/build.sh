#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
rm -f build/checked.dtb
echo 'eee0408fc8beea9b6f84b49386ef633c7138a7cb7430785f5e5d359160c4a891  reference.dts' | sha256sum -c -
dtc -v
for n in reference ebaz4205-eth125; do
  dtc -I dts -O dtb -o "build/$n.dtb" "$n.dts" 2>"build/$n.warnings" || { cat "build/$n.warnings"; exit 1; }
  dtc -q -s -I dtb -O dts -o "build/$n.sorted.dts" "build/$n.dtb"
done
cat build/ebaz4205-eth125.warnings
awk '{ print } /^	compatible = "xlnx,zynq-7000";$/ {print "\tmodel = \"EBAZ4205 ETH125 (EBAZ-29.7 draft)\";"; found++} END {if(found!=1)exit 1}' build/reference.sorted.dts > build/expected.dts
diff -u build/expected.dts build/ebaz4205-eth125.sorted.dts
cp build/ebaz4205-eth125.dtb build/checked.dtb
sha256sum build/checked.dtb
echo 'PASS: only /model changed. Offline comparison only.'
