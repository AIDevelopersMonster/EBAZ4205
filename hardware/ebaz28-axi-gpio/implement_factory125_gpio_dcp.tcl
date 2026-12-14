# EBAZ-28.2R FACTORY_125: offline implementation, no constraints changes or target access.
source [file join [file dirname [info script]] route_guard.tcl]
proc ebaz28_check_linked_design {} {
    set boxes [get_cells -hierarchical -filter {IS_BLACKBOX == 1}]
    puts [list EBAZ28_UNRESOLVED_BLACKBOX_COUNT [llength $boxes]]
    if {[llength $boxes]} {error "STOP: unresolved black boxes: $boxes"}
    if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: unexpected part"}
    foreach {bit pkg} {0 W14 1 W13} {
        set name [format {ebaz28_led_o[%d]} $bit]
        set port [get_ports -quiet $name]
        if {[llength $port] != 1 || [get_property DIRECTION $port] ne "OUT" || [get_property PACKAGE_PIN $port] ne $pkg || [get_property IOSTANDARD $port] ne "LVCMOS33"} {
            error "STOP: LED port constraints differ: $name"
        }
        puts [list EBAZ28_ROUTE_LED_PORT $name $pkg LVCMOS33]
    }
    foreach {name period} {clk_fpga_0 8.0 clk_fpga_3 24.0} {
        set clock [get_clocks -quiet $name]
        if {[llength $clock] != 1} {error "STOP: missing clock $name"}
        set actual [get_property PERIOD $clock]
        if {![string is double -strict $actual] || abs($actual-$period) > 0.000001} {error "STOP: clock period mismatch $name $actual"}
        puts [list EBAZ28_ROUTE_CLOCK $name $actual]
    }
}
if {$argc != 2} {error "Usage: implement_factory125_gpio_dcp.tcl copied.dcp report_dir"}
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {![file isfile $dcp] || ![file isdirectory $out]} {error "STOP: missing DCP or reports directory"}
set work [file dirname $out]
if {![string match RT125_* [file tail $work]] || ![string equal -nocase [file dirname $dcp] $work] || [file tail $dcp] ne "ebaz28_factory125_synth_input.dcp"} {
    error "STOP: require isolated RT125_ work directory and FACTORY_125 DCP copy"
}
if {[file exists [file join $out ebaz28_routed_candidate.dcp]]} {error "STOP: output already exists"}
open_checkpoint $dcp
ebaz28_check_linked_design
puts "FACTORY125_ROUTE_INPUT_GATE_PASS (LINKED DCP, 8/24 ns, NO NEW CONSTRAINTS)"
opt_design
place_design
write_checkpoint [file join $out ebaz28_placed_private.dcp]
route_design
report_route_status -file [file join $out route_status.rpt]
report_utilization -file [file join $out route_utilization.rpt]
report_utilization -hierarchical -file [file join $out route_utilization_hier.rpt]
report_clocks -file [file join $out route_clocks.rpt]
report_io -file [file join $out route_io.rpt]
report_drc -no_waivers -file [file join $out route_drc.rpt]
report_methodology -no_waivers -file [file join $out route_methodology.rpt]
report_timing_summary -file [file join $out route_timing_summary.rpt]
check_timing -verbose -file [file join $out route_check_timing.rpt]
report_clock_interaction -file [file join $out route_clock_interaction.rpt]
write_checkpoint [file join $out ebaz28_routed_candidate.dcp]
ebaz28_check_linked_design
set placed [report_route_status -boolean_check PLACED_FULLY]
set routed [report_route_status -boolean_check ROUTED_FULLY]
set errors [report_route_status -boolean_check ERRORS_IN_ROUTES]
puts [list EBAZ28_ROUTE_FLAGS $placed $routed $errors]
ebaz28_check_route_flags $placed $routed $errors
set blocking {}
foreach v [get_drc_violations] {
    set severity [string tolower [get_property SEVERITY $v]]
    if {$severity eq "error" || $severity eq "critical warning"} {lappend blocking [list $v $severity]}
}
puts [list EBAZ28_ROUTE_BLOCKING_DRC_COUNT [llength $blocking]]
if {[llength $blocking]} {error "STOP: blocking DRC violations: $blocking"}
foreach mode {setup hold} {
    set path [get_timing_paths -$mode -max_paths 1 -no_report_unconstrained]
    if {[llength $path] != 1} {error "STOP: no constrained $mode path"}
    set slack [get_property SLACK $path]
    puts [list EBAZ28_ROUTE_WORST_SLACK $mode $slack]
    ebaz28_check_route_slack $mode $slack
}
close_design
puts "EBAZ28_FACTORY125_ROUTE_ONLY_COMPLETE (PRELIMINARY GATES PASS; NO BITSTREAM OR PROGRAMMING)"
puts "STOP FOR REVIEW: pulse width, timing groups, unconstrained endpoints, DRC/methodology, GPIO OOC 10/8 ns warning, physical board constraints"
