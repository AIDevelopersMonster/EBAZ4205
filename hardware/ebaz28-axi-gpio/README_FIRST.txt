EBAZ-28.1B — Standard Xilinx AXI GPIO on EBAZ4205 (no hardware blinker)

Start with hardware/ebaz28-axi-gpio/README_RU.md.

Contents:
- add_axi_gpio_to_ps7.tcl: Vivado block design insertion on a *trusted* existing PS7 configuration
- ebaz28_leds_reference.xdc: W14/W13 (red/green) physical pin reference
- ebaz28-axi-gpio-legacy.dtsi.in: Linux 4.6 GPIO controller node TEMPLATE
- read_only_target_inventory.sh: stock Linux read-only audit
- contract_test.py: offline STATIC contract checks

This package has PASSED only static Python contract checks and Tcl parse.
No Vivado or hardware testing has been performed. Does NOT provide
bootable bitstream/DTB/FSBL or guarantee safe Linux boot.

No auto-blinking is implemented. AXI GPIO reg 0x0 is DATA,
reg 0x4 is TRI, default DATA=0b11 (LEDs off for active-low outputs).
PROPOSED new AXI base=0x41200000; confirm physical memory map first.

Never hot-load experimental PL or write factory NAND.
