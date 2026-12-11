#!/bin/sh
# EBAZ-28 read-only GPIO+PS UART+AXI inventory for STOCK EBAZ4205 Linux.
# No MMIO reads/writes, no GPIO export, no NAND writes, no bitstream changes.
echo '=== EBAZ28 READ-ONLY INVENTORY ==='
echo '--- KERNEL ---'
uname -a
echo '--- BOOTARGS ---'
cat /proc/cmdline 2>/dev/null
echo '--- UART ---'
ls -l /dev/ttyPS* /dev/ttyUL* 2>/dev/null
echo '--- GPIO CHIPS ---'
ls -la /sys/class/gpio/ 2>/dev/null
for chip in /sys/class/gpio/gpiochip*; do
    [ -d "$chip" ] || continue
    printf '%s base=' "$chip"
    cat "$chip/base" 2>/dev/null
    printf '%s label=' "$chip"
    cat "$chip/label" 2>/dev/null
    printf '%s ngpio=' "$chip"
    cat "$chip/ngpio" 2>/dev/null
done
echo '--- GPIO DRIVERS ---'
ls -la /sys/bus/platform/drivers/gpio-xilinx /sys/bus/platform/drivers/gpio-zynq 2>/dev/null
echo '--- DT PL NODES ---'
ls -la /proc/device-tree/amba_pl/ 2>/dev/null
echo '--- KERNEL CONFIG (if enabled) ---'
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz 2>/dev/null | grep -E '^CONFIG_(GPIO_XILINX|GPIO_SYSFS|GPIOLIB|LEDS_GPIO|LEDS_CLASS)='
else
    echo 'NO /proc/config.gz (cannot infer missing drivers)'
fi
echo '--- PLATFORM MMIO RESOURCES ---'
cat /proc/iomem 2>/dev/null
echo '=== END READ-ONLY INVENTORY ==='
