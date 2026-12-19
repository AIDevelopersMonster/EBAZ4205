# Offline .bit candidate only. Not a release or permission to program a device.
set here [file dirname [file normalize [info script]]]
source [file join $here factory125_bitstream_report_guard.tcl]
if {$argc != 3 || [lindex $argv 2] ne "OFFLINE_CANDIDATE_ONLY"} {
    error "Usage: write_factory125_gpio_bitstream_candidate.tcl copied_routed.dcp output_dir OFFLINE_CANDIDATE_ONLY"
}
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set bit [file join $out ebaz28_factory125_gpio_OFFLINE_ONLY.bit]
if {![file isfile $dcp] || ![file isdirectory $out] || [file exists $bit]} {
    error "STOP: invalid candidate input/output or existing bitstream"
}
set work [file dirname $out]
if {![string match BT125_* [file tail $work]] || ![string equal -nocase [file dirname $dcp] $work] || [file tail $dcp] ne "ebaz28_factory125_routed_input.dcp" || [file tail $out] ne "reports"} {
    error "STOP: require isolated BT125_ directory and FACTORY_125 copied checkpoint"
}
if {[version -short] ne "2025.2.1"} {error "STOP: require reviewed Vivado 2025.2.1"}
open_checkpoint $dcp
if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: unexpected part"}
set boxes [get_cells -quiet -hierarchical -filter {IS_BLACKBOX == 1}]
if {[llength $boxes]} {error "STOP: unresolved black boxes: $boxes"}
foreach {bitno pkg} {0 W14 1 W13} {
    set name [format {ebaz28_led_o[%d]} $bitno]
    set port [get_ports -quiet $name]
    if {[llength $port] != 1 || [get_property DIRECTION $port] ne "OUT" || [get_property PACKAGE_PIN $port] ne $pkg || [get_property IOSTANDARD $port] ne "LVCMOS33"} {
        error "STOP: unexpected LED port $name"
    }
}
foreach {name period} {clk_fpga_0 8.0 clk_fpga_3 24.0} {
    set c [get_clocks -quiet $name]
    if {[llength $c] != 1} {error "STOP: missing clock $name"}
    set actual [get_property PERIOD $c]
    if {![string is double -strict $actual] || abs($actual-$period)>0.000001} {error "STOP: changed clock $name"}
}
if {[lsort [get_clocks -quiet]] ne {clk_fpga_0 clk_fpga_3}} {error "STOP: unexpected clock set"}
ebaz28_factory125_check_route_flags [report_route_status -boolean_check PLACED_FULLY] [report_route_status -boolean_check ROUTED_FULLY] [report_route_status -boolean_check ERRORS_IN_ROUTES]
report_route_status -file [file join $out pre_bit_route_status.rpt]
report_clocks -file [file join $out pre_bit_clocks.rpt]
report_clock_interaction -file [file join $out pre_bit_clock_interaction.rpt]
report_drc -no_waivers -file [file join $out pre_bit_drc.rpt]
if {[llength [get_drc_violations -quiet]]} {error "STOP: DRC violation before bitstream"}
report_methodology -no_waivers -file [file join $out pre_bit_methodology.rpt]
report_timing_summary -file [file join $out pre_bit_timing_summary.rpt]
check_timing -verbose -file [file join $out pre_bit_check_timing.rpt]
ebaz28_check_factory125_bit_reports [ebaz28_read_report [file join $out pre_bit_timing_summary.rpt]] [ebaz28_read_report [file join $out pre_bit_check_timing.rpt]] [ebaz28_read_report [file join $out pre_bit_methodology.rpt]] [ebaz28_read_report [file join $out pre_bit_drc.rpt]] [ebaz28_read_report [file join $out pre_bit_route_status.rpt]] [ebaz28_read_report [file join $out pre_bit_clock_interaction.rpt]]
puts "EBAZ28_FACTORY125_BIT_INPUT_GATE_PASS (NO DESIGN OR CONSTRAINT CHANGES)"
# Vivado performs its own bitstream checks. Do not waive or demote violations.
write_bitstream $bit
if {![file isfile $bit] || [file size $bit] <= 0} {error "STOP: bitstream missing or empty"}
puts [list EBAZ28_FACTORY125_BIT_FILE_BYTES [file size $bit]]
close_design
puts "EBAZ28_FACTORY125_BITSTREAM_CANDIDATE_COMPLETE (OFFLINE ONLY; NOT APPROVED FOR PROGRAMMING)"
