#!/usr/bin/env python3
"""Static-only assertions for EBAZ-28.2, NOT Vivado or hardware verification."""
from pathlib import Path
import re

root=Path(__file__).resolve().parent
script=(root/'build_existing_ps7.tcl').read_text(encoding='utf-8')
legacy=(root/'add_axi_gpio_to_ps7.tcl').read_text(encoding='utf-8')
xdc=(root/'ebaz28_leds_reference.xdc').read_text(encoding='utf-8')
checks={
 'validated_input_project_required': 'EBAZ28_PROJECT_XPR' in script and 'EBAZ28_BD_FILE' in script,
 'target_part_guard': 'xc7z010clg400-1' in script,
 'ps7_config_snapshot_before_after': 'ebaz28_ps7_gpio_delta $original_ps_config $after_ps_config' in script and 'ps7_before.tcllist' in script and 'ps7_after.tcllist' in script,
 'reference_delta_gate': 'EBAZ28_PS7_GPIO_DELTA_GATE_PASS' in script and 'ps7_gpio_accepted_delta.tcllist' in script,
 'ps7_type_guard': 'processing_system7' in script,
 'default_bd_only_no_route': 'set build_mode "bd_only"' in script,
 'route_is_explicit_optin': 'if {$build_mode eq "bd_only"}' in script,
 'vivado_validate_bd': 'validate_bd_design' in legacy,
 'vivado_generate_target': 'generate_target all $bd_obj' in script,
 'vivado_wrapper': 'make_wrapper -files $bd_obj -top' in script,
 'vivado_synth': 'launch_runs synth_1' in script,
 'vivado_route': 'launch_runs impl_1 -to_step route_design' in script,
 'vivado_drc': 'report_drc -file' in script,
 'vivado_timing': 'report_timing_summary -file' in script,
 'vivado_unconstrained_gate': 'no constrained setup timing paths' in script,
 'vivado_checkpoint_is_private': 'ebaz28_routed_private.dcp' in script,
 'no_bitstream_generation': not re.search(r'^\s*write_bitstream\b', script, re.M),
 'no_device_programming': not re.search(r'^\s*(?:program_hw_devices|write_cfgmem|refresh_hw_device)\b',script,re.M),
 'no_nand_write': not re.search(r'^\s*(?:nand|flashcp|mtd_debug)\b',script,re.M),
 'reference_w14': 'PACKAGE_PIN W14' in xdc,
 'reference_w13': 'PACKAGE_PIN W13' in xdc,
 'standard_axi_gpio_ip': 'xilinx.com:ip:axi_gpio:2.0' in legacy,
 'standard_2bit': 'CONFIG.C_GPIO_WIDTH {2}' in legacy,
 'standard_data_address': '0x41200000' in legacy,
 'no_automatic_led_blinker': 'create_bd_cell -type ip -vlnv xilinx.com:ip:axi_timer' not in legacy,
}
for name, passed in checks.items():
    print(f"{'PASS' if passed else 'FAIL'}: {name}")
if not all(checks.values()):
    raise SystemExit('EBAZ28_STAGE2_STATIC_TEST_FAIL')
print('EBAZ28_STAGE2_STATIC_TEST_PASS (TEXT/SCRIPT CHECKS ONLY, NO VIVADO)')
