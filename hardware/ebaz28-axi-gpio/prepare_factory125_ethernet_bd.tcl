# EBAZ-28.3A: BD-only MII/MDIO logical candidate on a verified FC copy.
# NO Ethernet XDC, NO synthesis, NO bitstream, NO device access.
# Reference: UG585 GMII/MII Interface via EMIO; KeitetsuWorks/EBAZ4205
# e72fd06a69686596ef210c8cc1d8a0ea071180e1 (MIT), interface topology reference.
proc eth125_one {obj label} {
    if {[llength $obj] != 1} {error "STOP: expected one $label, found $obj"}
    return [lindex $obj 0]
}
proc eth125_pin {name} {return [eth125_one [get_bd_pins -quiet $name] $name]}
proc eth125_free_pin {name} {
    set p [eth125_pin $name]
    if {[llength [get_bd_nets -quiet -of_objects $p]]} {error "STOP: Ethernet pin already connected: $name"}
    return $p
}
proc eth125_free_intf {name} {
    set p [eth125_one [get_bd_intf_pins -quiet $name] $name]
    if {[llength [get_bd_intf_nets -quiet -of_objects $p]]} {error "STOP: interface already connected: $name"}
    return $p
}
proc eth125_report {out stem ps} {
    set f [open [file join $out "$stem.txt"] w]
    try {
        foreach p [lsort [get_bd_pins -quiet -of_objects [get_bd_cells $ps]]] {
            if {![string match *ENET0* $p] && ![string match *FCLK* $p]} {continue}
            puts $f [list PIN $p [get_property -quiet DIR $p] [get_bd_nets -quiet -of_objects $p] [get_property -quiet CONFIG.FREQ_HZ $p]]
        }
        foreach p [get_bd_intf_pins -quiet -of_objects [get_bd_cells $ps]] {
            if {[string match *ETHERNET* $p] || [string match *ENET0* $p]} {
                puts $f [list INTF $p [get_bd_intf_nets -quiet -of_objects $p]]
            }
        }
        foreach p [get_bd_ports -quiet] {
            puts $f [list PORT $p [get_property -quiet DIR $p] [get_bd_nets -quiet -of_objects $p] [get_property -quiet CONFIG.FREQ_HZ $p]]
        }
        foreach p [get_bd_intf_ports -quiet] {puts $f [list INTF_PORT $p [get_bd_intf_nets -quiet -of_objects $p]]}
        foreach s [get_bd_addr_segs -quiet -of_objects [get_bd_addr_spaces -quiet $ps/Data]] {
            puts $f [list ADDR $s [get_property -quiet OFFSET $s] [get_property -quiet RANGE $s]]
        }
    } finally {close $f}
}
proc eth125_connect {a b} {connect_bd_net [eth125_pin $a] [eth125_pin $b]}
proc eth125_check_gpio {ps} {
    set hz [ebaz28_verify_gpio_reset_and_clock $ps ebaz28_axi_gpio ebaz28_axi_interconnect ebaz28_axi_reset ebaz28_locked ebaz28_debug_inactive]
    if {$hz != 125000000} {error "STOP: AXI clock changed"}
    set segs [get_bd_addr_segs -quiet -of_objects [get_bd_addr_spaces -quiet $ps/Data]]
    set found 0
    foreach s $segs {
        if {[string match *ebaz28_axi_gpio* $s] && [get_property OFFSET $s] == 0x41200000 && [get_property RANGE $s] in {0x00010000 0x10000 65536 64K 64k}} {incr found}
    }
    # RANGE can be formatted as 64K by some tools; the snapshot is still reported.
    if {$found != 1} {error "STOP: AXI GPIO address not independently matched, inspect address report"}
}
proc eth125_prepare {xpr bd out} {
    set xpr [file normalize $xpr]; set bd [file normalize $bd]; set out [file normalize $out]
    set pd [file dirname $xpr]; set work [file dirname $pd]
    if {![string match ETH125_* [file tail $work]] || ![string equal -nocase [file dirname $out] $work]} {error "STOP: require isolated ETH125_ copy"}
    if {[version -short] ne "2025.2.1"} {error "STOP: require reviewed Vivado 2025.2.1"}
    open_project $xpr
    if {![string equal -nocase [file normalize [get_property DIRECTORY [current_project]]] $pd]} {error "STOP: project not the copy"}
    if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: wrong part"}
    foreach f [get_files -all -quiet] {
        set path [file normalize [get_property NAME $f]]
        if {[file tail $path] eq "ebaz28_leds_reference.xdc"} {continue}
        if {[string first [string tolower "$pd/"] [string tolower $path]] != 0} {error "STOP: source outside copy: $path"}
    }
    open_bd_design $bd
    set ps processing_system7_0
    set cell [eth125_one [get_bd_cells -quiet $ps] "PS7"]
    set expected [factory125_read_snapshot [file join $out factory_clock_after_validate.tcllist]]
    factory125_check_snapshot $cell $expected $out ps7_before.tcllist
    eth125_report $out bd_before $ps
    # Keep only verified PS configuration; no PS7 property writes.
    foreach {k expected_value} {CONFIG.PCW_EN_ENET0 1 CONFIG.PCW_ENET0_ENET0_IO EMIO CONFIG.PCW_ENET0_GRP_MDIO_ENABLE 1 CONFIG.PCW_ENET0_GRP_MDIO_IO EMIO CONFIG.PCW_ENET0_PERIPHERAL_CLKSRC External} {
        if {[get_property $k $cell] ne $expected_value} {error "STOP: GEM0 config differs: $k"}
    }
    eth125_check_gpio $ps
    foreach n {ENET0_GMII_RX_CLK ENET0_GMII_RX_DV ENET0_GMII_RXD ENET0_GMII_TX_CLK ENET0_GMII_TXD ENET0_GMII_TX_EN} {eth125_free_pin $ps/$n}
    set mdio [eth125_free_intf $ps/MDIO_ETHERNET_0]
    # Explicitly zero extend MII RX[3:0] to the PS GMII[7:0]; transmit low nibble.
    set concat [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconcat:2.1 eth125_rx_extend]
    set_property -dict {CONFIG.NUM_PORTS 2 CONFIG.IN0_WIDTH 4 CONFIG.IN1_WIDTH 4} $concat
    set slice [create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 eth125_tx_slice]
    set_property -dict {CONFIG.DIN_WIDTH 8 CONFIG.DIN_FROM 3 CONFIG.DIN_TO 0 CONFIG.DOUT_WIDTH 4} $slice
    set zero [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 eth125_rx_upper_zero]
    set_property -dict {CONFIG.CONST_WIDTH 4 CONFIG.CONST_VAL 0} $zero
    eth125_connect eth125_rx_upper_zero/dout eth125_rx_extend/In1
    eth125_connect eth125_rx_extend/dout $ps/ENET0_GMII_RXD
    eth125_connect $ps/ENET0_GMII_TXD eth125_tx_slice/Din
    connect_bd_net [create_bd_port -dir I -from 3 -to 0 eth125_rxd] [eth125_pin eth125_rx_extend/In0]
    connect_bd_net [create_bd_port -dir O -from 3 -to 0 eth125_txd] [eth125_pin eth125_tx_slice/Dout]
    foreach {name pin dir type} {
        eth125_rx_clk ENET0_GMII_RX_CLK I clk
        eth125_tx_clk ENET0_GMII_TX_CLK I clk
        eth125_rx_dv ENET0_GMII_RX_DV I data
        eth125_tx_en ENET0_GMII_TX_EN O data
    } {
        if {$type eq "clk"} {
            set p [create_bd_port -dir $dir -type clk $name]
            set_property CONFIG.FREQ_HZ 25000000 $p
        } else {set p [create_bd_port -dir $dir $name]}
        connect_bd_net $p [eth125_pin $ps/$pin]
    }
    set p [create_bd_intf_port -mode Master -vlnv xilinx.com:interface:mdio_rtl:1.0 eth125_mdio]
    connect_bd_intf_net $p $mdio
    # Additional PS pins are deliberately not assigned or silently tied off here.
    # Their presence/connectivity is reported and must be reviewed against the board.
    # Clock source candidate only. No package pin or IOSTANDARD is assigned.
    set clk [create_bd_cell -type ip -vlnv xilinx.com:ip:clk_wiz:6.0 eth125_phy_clock]
    set_property -dict {CONFIG.PRIM_IN_FREQ 125.000 CONFIG.PRIM_SOURCE No_buffer CONFIG.CLKOUT1_REQUESTED_OUT_FREQ 25.000 CONFIG.USE_RESET false} $clk
    eth125_connect $ps/FCLK_CLK0 eth125_phy_clock/clk_in1
    set ref [create_bd_port -dir O -type clk eth125_phy_refclk25]
    set_property CONFIG.FREQ_HZ 25000000 $ref
    connect_bd_net [eth125_pin eth125_phy_clock/clk_out1] $ref
    eth125_report $out bd_candidate_before_validate $ps
    validate_bd_design
    eth125_report $out bd_after $ps
    factory125_check_snapshot $cell $expected $out ps7_after.tcllist
    eth125_check_gpio $ps
    set freq [get_property CONFIG.FREQ_HZ [eth125_pin eth125_phy_clock/clk_out1]]
    if {![string is double -strict $freq] || abs($freq-25000000)>1} {error "STOP: candidate clock metadata differs: $freq"}
    set f [open [file join $out clock_wizard.txt] w]
    foreach k [lsort [list_property $clk]] {if {[string match CONFIG.* $k]} {puts $f [list $k [get_property $k $clk]]}}
    close $f
    save_bd_design
    close_project
    puts "EBAZ28_ETH125_BD_ONLY_COMPLETE (NO SYNTH/ROUTE/BITSTREAM/BOARD; NO ETHERNET XDC)"
}
if {[info exists ::eth125_parse_only] && $::eth125_parse_only} {return}
set here [file dirname [file normalize [info script]]]
set ::ebaz28_synth_test_mode 1
source [file join $here synth_factory125_gpio_bd.tcl]
source [file join $here add_axi_gpio_to_ps7.tcl]
if {$argc != 3} {error "Usage: prepare_factory125_ethernet_bd.tcl copied.xpr copied.bd report_dir"}
eth125_prepare {*}$argv
