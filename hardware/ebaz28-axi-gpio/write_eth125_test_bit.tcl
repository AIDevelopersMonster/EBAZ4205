# EBAZ-28.3C: experimental bitstream, no actual hardware operation.
proc read_report {p} {
    set f [open $p r]
    try {return [read $f]} finally {close $f}
}
proc eth_test_gate {timing checks drc route} {
    if {![regexp -line {^[ \t]*1\.310[ \t]+0\.000[ \t]+0[ \t]+1203[ \t]+0\.014[ \t]+0\.000[ \t]+0[ \t]+1203[ \t]+3\.020[ \t]+0\.000[ \t]+0[ \t]+618[ \t]*$} $timing] || [string first {All user specified timing constraints are met.} $timing]<0} {
        error "STOP: timing summary differs from reviewed ER125 candidate"
    }
    foreach {k n} {no_clock 0 constant_clock 0 pulse_width_clock 0 unconstrained_internal_endpoints 0 no_input_delay 5 no_output_delay 7 multiple_clock 0 generated_clocks 0 loops 0 partial_input_delay 0 partial_output_delay 0 latch_loops 0} {
        if {![regexp [format {checking %s \(%d\)} $k $n] $checks]} {error "STOP: changed check_timing: $k"}
    }
    foreach p {eth125_rx_dv {eth125_rxd[0]} {eth125_rxd[1]} {eth125_rxd[2]} {eth125_rxd[3]} {eth125_tx_en[0]} {eth125_txd[0]} {eth125_txd[1]} {eth125_txd[2]} {eth125_txd[3]} {ebaz28_led_o[0]} {ebaz28_led_o[1]}} {
        if {[lsearch -exact [split $checks "\n"] $p] < 0} {error "STOP: changed missing delay endpoints: $p"}
    }
    if {![regexp -line {^[ \t]*Checks found:[ \t]+0[ \t]*$} $drc]} {error "STOP: DRC not clean"}
    foreach {label count} {{routable nets} 1068 {fully routed nets} 1068 {nets with routing errors} 0} {
        if {![regexp -line [format {^[ \t]*# of %s\.+[ \t]*:[ \t]*%s[ \t]*:[ \t]*$} $label $count] $route]} {error "STOP: changed route count: $label"}
    }
    puts "ETH125_REVIEWED_ROUTE_GATE_PASS (EXTERNAL MII DELAYS NOT SIGNED OFF)"
}
if {[info exists ::eth125_bit_parse_only] && $::eth125_bit_parse_only} {return}
if {$argc != 2} {error "Usage: write_eth125_test_bit.tcl local.dcp report_dir"}
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set work [file dirname $out]
set bit [file join $out ebaz28_eth125_mii_TEST.bit]
if {![string match EB125_* [file tail $work]] || [file dirname $dcp] ne $work || [file tail $out] ne "reports" || ![file isfile $dcp] || [file exists $bit]} {error "STOP: isolated EB125 directory required"}
if {[version -short] ne "2025.2.1"} {error "STOP: unexpected Vivado"}
open_checkpoint $dcp
if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: unexpected FPGA part"}
if {[llength [get_cells -quiet -hierarchical -filter {IS_BLACKBOX == 1}]]} {error "STOP: black boxes"}
foreach {p pkg dir} {
    {ebaz28_led_o[0]} W14 OUT {ebaz28_led_o[1]} W13 OUT
    eth125_rx_clk U14 IN eth125_tx_clk U15 IN eth125_rx_dv W16 IN {eth125_tx_en[0]} W19 OUT
    {eth125_rxd[0]} Y16 IN {eth125_rxd[1]} V16 IN {eth125_rxd[2]} V17 IN {eth125_rxd[3]} Y17 IN
    {eth125_txd[0]} W18 OUT {eth125_txd[1]} Y18 OUT {eth125_txd[2]} V18 OUT {eth125_txd[3]} Y19 OUT
    eth125_mdio_mdc W15 OUT eth125_mdio_mdio_io Y14 INOUT
} {
    set port [get_ports -quiet $p]
    if {[llength $port]!=1 || [get_property PACKAGE_PIN $port] ne $pkg || [get_property DIRECTION $port] ne $dir || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "STOP: unexpected physical port $p"}
}
if {[llength [get_ports -quiet -filter {PACKAGE_PIN == U18}]] || [llength [get_ports -quiet *refclk25*]]} {error "STOP: U18 clock drive present"}
if {[lsort [get_clocks -quiet]] ne {clk_fpga_0 clk_fpga_3 eth125_rx_mii eth125_tx_mii}} {error "STOP: changed clocks"}
foreach {name period} {clk_fpga_0 8.0 clk_fpga_3 24.0 eth125_rx_mii 40.0 eth125_tx_mii 40.0} {
    if {abs([get_property PERIOD [get_clocks $name]]-$period)>0.001} {error "STOP: changed clock $name"}
}
if {![report_route_status -boolean_check PLACED_FULLY] || ![report_route_status -boolean_check ROUTED_FULLY] || [report_route_status -boolean_check ERRORS_IN_ROUTES]} {error "STOP: incomplete routing"}
report_route_status -file [file join $out pre_bit_route_status.rpt]
report_clocks -file [file join $out pre_bit_clocks.rpt]
report_io -file [file join $out pre_bit_io.rpt]
report_drc -no_waivers -file [file join $out pre_bit_drc.rpt]
if {[llength [get_drc_violations -quiet]]} {error "STOP: DRC violations"}
report_methodology -no_waivers -file [file join $out pre_bit_methodology.rpt]
report_timing_summary -file [file join $out pre_bit_timing_summary.rpt]
check_timing -verbose -file [file join $out pre_bit_check_timing.rpt]
eth_test_gate [read_report [file join $out pre_bit_timing_summary.rpt]] [read_report [file join $out pre_bit_check_timing.rpt]] [read_report [file join $out pre_bit_drc.rpt]] [read_report [file join $out pre_bit_route_status.rpt]]
write_bitstream $bit
if {![file isfile $bit] || [file size $bit]<=0} {error "STOP: bitstream not generated"}
close_design
puts "EBAZ28_ETH125_TEST_BIT_COMPLETE"
