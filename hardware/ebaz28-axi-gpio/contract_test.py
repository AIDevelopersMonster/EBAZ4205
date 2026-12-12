#!/usr/bin/env python3
"""Offline contract checks only; NOT a Vivado/DRC/STA/hardware test."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
script=(ROOT/'add_axi_gpio_to_ps7.tcl').read_text()
xdc=(ROOT/'ebaz28_leds_reference.xdc').read_text()
dts=(ROOT/'ebaz28-axi-gpio-legacy.dtsi.in').read_text()
checks={
  'axi_gpio_standard_ip': 'xilinx.com:ip:axi_gpio:2.0' in script,
  'axi_interconnect': 'xilinx.com:ip:axi_interconnect:2.1' in script,
  'width_2': 'CONFIG.C_GPIO_WIDTH {2}' in script,
  'outputs': 'CONFIG.C_ALL_OUTPUTS {1}' in script,
  'reset_off': 'CONFIG.C_DOUT_DEFAULT {0x00000003}' in script,
  'fixed_outputs_no_tri_write': not re.search(r'^\s*CONFIG\.C_TRI_DEFAULT\s+\{', script, re.M),
  'reset_clock_readback': 'EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS' in script,
  'reset_polarity_not_written': not re.search(r'^\s*set_property.*C_EXT_RESET_HIGH',script,re.M),
  'no_irq': 'CONFIG.C_INTERRUPT_PRESENT {0}' in script,
  'address': 'assign_bd_address -offset 0x41200000 -range 64K' in script,
  'led0_red_w14': bool(re.search(r'PACKAGE_PIN W14 \[get_ports \{ebaz28_led_o\[0\]\}\]',xdc)),
  'led1_green_w13': bool(re.search(r'PACKAGE_PIN W13 \[get_ports \{ebaz28_led_o\[1\]\}\]',xdc)),
  'legacy_of_compatible': 'compatible = "xlnx,xps-gpio-1.00.a";' in dts,
  'dt_gpio_controller': 'gpio-controller;' in dts,
  'dt_celltwo': '#gpio-cells = <2>;' in dts,
  'no_heartbeat': 'linux,default-trigger' not in script + xdc + dts,
  'no_counter': not re.search(r'create_bd_cell.*(counter|timer)',script),
}
for key,ok in checks.items():
  print(('PASS' if ok else 'FAIL')+': '+key)
if not all(checks.values()):
  raise SystemExit('EBAZ28_AXI_GPIO_CONTRACT_CHECK_FAIL')
print('EBAZ28_AXI_GPIO_CONTRACT_CHECK_PASS (STATIC ONLY, NOT VIVADO)')
