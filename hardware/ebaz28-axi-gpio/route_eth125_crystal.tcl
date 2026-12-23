# EBAZ-28.3B: offline route, on-board PHY crystal assumed.
# No BIT, no hardware access. No U18 drive. No timing exceptions.
set here [file dirname [file normalize [info script]]]
set ::eth125_parse_only 1
source [file join $here prepare_factory125_ethernet_bd.tcl]
set ::ebaz28_synth_test_mode 1
source [file join $here synth_factory125_gpio_bd.tcl]
source [file join $here add_axi_gpio_to_ps7.tcl]
proc eth125_route {xpr bd out} {
    foreach v {xpr bd out} {set $v [file normalize [set $v]]}
    set pd [file dirname $xpr]
    if {![string match ER125_* [file tail [file dirname $pd]]] || [file dirname $out] ne [file dirname $pd]} {error "STOP: isolated ER125 copy required"}
    if {[version -short] ne "2025.2.1"} {error "STOP: unexpected Vivado"}
    open_project $xpr
    if {![string equal -nocase [file normalize [get_property DIRECTORY [current_project]]] $pd]} {error "STOP: wrong project"}
    if {[get_property PART [current_project]] ne "xc7z010clg400-1"} {error "STOP: wrong part"}
    foreach o [get_runs] {
        set path [file normalize [get_property DIRECTORY $o]]
        if {[string first [string tolower "$pd/"] [string tolower "$path/"]] != 0} {error "STOP: external run $path"}
    }
    foreach o [get_files -all -quiet] {
        set path [file normalize [get_property NAME $o]]
        if {[file tail $path] eq "ebaz28_leds_reference.xdc"} {continue}
        if {[string first [string tolower "$pd/"] [string tolower $path]] != 0} {error "STOP: external source $path"}
    }
    set cs [get_filesets constrs_1]
    set oldxdc [get_files -quiet -of_objects $cs]
    if {[llength $oldxdc] != 1 || [file tail [get_property NAME $oldxdc]] ne "ebaz28_leds_reference.xdc"} {error "STOP: unexpected project XDC"}
    if {[ebaz28_read_text [get_property NAME $oldxdc]] ne [ebaz28_read_text [file join $::ebaz28_synth_script_dir ebaz28_leds_reference.xdc]]} {error "STOP: LED XDC mismatch"}
    open_bd_design $bd
    set ps processing_system7_0
    set expected [factory125_read_snapshot [file join $out factory_clock_after_validate.tcllist]]
    factory125_check_snapshot [get_bd_cells $ps] $expected $out ps7_before.tcllist
    eth125_check_gpio $ps
    # Remove clock output entirely. Never drive U18 in this candidate.
    delete_bd_objs [eth125_one [get_bd_ports -quiet eth125_phy_refclk25] refclk]
    delete_bd_objs [eth125_one [get_bd_cells -quiet eth125_phy_clock] clock_wizard]
    # EBAZ4205 schematic has no routed COL/TXER/CRS/RXER MII signals.
    # Full-duplex experiment only. Explicit tie-off of absent input signals.
    set low [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 eth125_unused_inputs_zero]
    set_property -dict {CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 0} $low
    foreach n {ENET0_GMII_COL ENET0_GMII_CRS ENET0_GMII_RX_ER ENET0_EXT_INTIN} {
        connect_bd_net [get_bd_pins $low/dout] [eth125_free_pin $ps/$n]
    }
    validate_bd_design
    eth125_check_gpio $ps
    factory125_check_snapshot [get_bd_cells $ps] $expected $out ps7_after.tcllist
    eth125_report $out bd_after $ps
    save_bd_design
    close_bd_design [current_bd_design]
    set b [eth125_one [get_files -quiet $bd] BD]
    # Remove obsolete HDL wrapper from the fileset; do not delete original files.
    set top ps7_reference_bd_wrapper
    set wrappers {}
    foreach o [get_files -quiet -of_objects [get_filesets sources_1]] {
        if {[file rootname [file tail [get_property NAME $o]]] eq $top} {lappend wrappers $o}
    }
    if {[llength $wrappers] != 1} {error "STOP: expected one previous wrapper"}
    remove_files $wrappers
    generate_target -force all $b
    set newwrapper [make_wrapper -files $b -top]
    if {[llength $newwrapper] != 1 || ![file isfile $newwrapper]} {error "STOP: failed to generate wrapper: $newwrapper"}
    add_files -fileset sources_1 -norecurse $newwrapper
    set_property top $top [get_filesets sources_1]
    update_compile_order -fileset sources_1
    # Constraint mapping independently agrees with two published EBAZ pinouts.
    set pins {eth125_rx_clk U14 eth125_tx_clk U15 eth125_rx_dv W16 eth125_tx_en W19
        {eth125_rxd[0]} Y16 {eth125_rxd[1]} V16 {eth125_rxd[2]} V17 {eth125_rxd[3]} Y17
        {eth125_txd[0]} W18 {eth125_txd[1]} Y18 {eth125_txd[2]} V18 {eth125_txd[3]} Y19
        eth125_mdio_mdc W15 eth125_mdio_mdio_io Y14}
    set xdc [file join $pd eth125_mii_crystal.xdc]
    set f [open $xdc w]
    foreach {p pin} $pins {
        puts $f [format {set_property -dict {PACKAGE_PIN %s IOSTANDARD LVCMOS33} [get_ports {%s}]} $pin $p]
    }
    puts $f {create_clock -name eth125_rx_mii -period 40.000 [get_ports eth125_rx_clk]}
    puts $f {create_clock -name eth125_tx_mii -period 40.000 [get_ports eth125_tx_clk]}
    close $f
    add_files -fileset constrs_1 -norecurse $xdc
    file copy -force $xdc [file join $out eth125_mii_crystal.xdc]
    reset_run synth_1
    launch_runs synth_1 -jobs 4
    wait_on_run synth_1
    set sr [get_runs synth_1]
    ebaz28_check_synth_result [get_property PROGRESS $sr] [get_property STATUS $sr]
    open_run synth_1
    foreach {p pin} $pins {
        set port [eth125_one [get_ports -quiet $p] $p]
        if {[get_property PACKAGE_PIN $port] ne $pin || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "STOP: unexpected Ethernet constraint $p"}
        if {$p eq "eth125_mdio_mdio_io" && [get_property DIRECTION $port] ne "INOUT"} {error "STOP: MDIO direction"}
    }
    if {[llength [get_ports -quiet *refclk25*]]} {error "STOP: PHY clock output present"}
    report_io -file [file join $out synth_io.rpt]
    close_design
    reset_run impl_1
    launch_runs impl_1 -to_step route_design -jobs 4
    wait_on_run impl_1
    set ir [get_runs impl_1]
    set stat [get_property STATUS $ir]
    puts [list ETH125_ROUTE_STATUS [get_property PROGRESS $ir] $stat]
    if {[get_property PROGRESS $ir] ne "100%" || ![string match -nocase "*route_design*complete*" $stat] || [regexp -nocase {error|fail|cancel} $stat]} {error "STOP: implementation did not complete"}
    open_run impl_1
    foreach {p pin} $pins {
        set port [eth125_one [get_ports -quiet $p] $p]
        if {[get_property PACKAGE_PIN $port] ne $pin || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "STOP: routed pin mismatch $p"}
    }
    foreach {n period} {clk_fpga_0 8.0 eth125_rx_mii 40.0 eth125_tx_mii 40.0} {
        set clk [eth125_one [get_clocks -quiet $n] $n]
        if {abs([get_property PERIOD $clk]-$period)>0.001} {error "STOP: routed clock mismatch $n"}
    }
    report_io -file [file join $out route_io.rpt]
    report_clocks -file [file join $out route_clocks.rpt]
    report_clock_interaction -file [file join $out route_clock_interaction.rpt]
    report_route_status -file [file join $out route_status.rpt]
    report_drc -file [file join $out route_drc.rpt]
    report_timing_summary -file [file join $out route_timing_summary.rpt]
    check_timing -verbose -file [file join $out route_check_timing.rpt]
    report_utilization -hierarchical -file [file join $out route_utilization.rpt]
    close_project
    puts "EBAZ28_ETH125_ROUTE_ONLY_COMPLETE"
    puts "REVIEW REQUIRED: external MII I/O timing not signed off; NO BIT, NO HARDWARE"
}
if {[info exists ::eth125_route_parse_only] && $::eth125_route_parse_only} {return}
if {$argc != 3} {error "Usage: route_eth125_crystal.tcl copied.xpr copied.bd report_dir"}
eth125_route {*}$argv
