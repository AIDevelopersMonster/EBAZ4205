# EBAZ-28.1B — standard Xilinx AXI GPIO: two software-controlled LEDs.
# No HDL blinker, timer, heartbeat, or custom Linux driver.
# SOURCE IN VIVADO ONLY into a NEW block design with a verified PS7 preset.
# No explicit PS7 parameter writes; Vivado can propagate GP0 clock metadata.
# The caller gates PS7 deltas after validation.
# Requested new MMIO base: 0x41200000 (PROPOSED; validate full address map).
# Outputs: ebaz28_led_o[0] red W14, [1] green W13; active-low on reference PCB.
# IP reset DATA default 0b11 (both LEDs off); All Outputs fixes direction.
# No TRI programming is required or tested.
# Never hot-load an experimental bitstream from running Linux or write NAND.

proc ebaz28_add_axi_gpio_leds {{ps_name processing_system7_0}} {
    set gpio_name ebaz28_axi_gpio
    set axi_name ebaz28_axi_interconnect
    set rst_name ebaz28_axi_reset
    set const_name ebaz28_locked
    set zero_name ebaz28_debug_inactive
    set led_port ebaz28_led_o

    if {[llength [get_bd_cells -quiet $ps_name]] != 1} {
        error "STOP: validated PS7 cell '$ps_name' required in open Vivado BD"
    }
    foreach existing [list $gpio_name $axi_name $rst_name $const_name $zero_name] {
        if {[llength [get_bd_cells -quiet $existing]]} {
            error "STOP: existing cell '$existing' would be overwritten"
        }
    }
    if {[llength [get_bd_ports -quiet $led_port]]} {
        error "STOP: existing BD output port '$led_port'"
    }
    if {[llength [get_bd_intf_pins -quiet ${ps_name}/M_AXI_GP0]] != 1} {
        error "STOP: PS7 M_AXI_GP0 missing; manually verify/enable in trusted PS7 preset"
    }
    foreach pin {FCLK_CLK0 FCLK_RESET0_N M_AXI_GP0_ACLK} {
        if {[llength [get_bd_pins -quiet ${ps_name}/$pin]] != 1} {
            error "STOP: missing PS7 pin: $pin"
        }
    }

    set gpio [create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 $gpio_name]
    set_property -dict [list \
        CONFIG.C_GPIO_WIDTH {2} \
        CONFIG.C_IS_DUAL {0} \
        CONFIG.C_ALL_INPUTS {0} \
        CONFIG.C_ALL_OUTPUTS {1} \
        CONFIG.C_DOUT_DEFAULT {0x00000003} \
        CONFIG.C_INTERRUPT_PRESENT {0}] $gpio

    set interconnect [create_bd_cell -type ip -vlnv xilinx.com:ip:axi_interconnect:2.1 $axi_name]
    set_property -dict [list CONFIG.NUM_SI {1} CONFIG.NUM_MI {1}] $interconnect
    set reset [create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset:5.0 $rst_name]
    # Vivado propagates reset polarity; read it back after validation.
    # Do not write read-only CONFIG.C_EXT_RESET_HIGH.
    set lock1 [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 $const_name]
    set_property -dict [list CONFIG.CONST_VAL {1} CONFIG.CONST_WIDTH {1}] $lock1
    set zero [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 $zero_name]
    set_property -dict [list CONFIG.CONST_VAL {0} CONFIG.CONST_WIDTH {1}] $zero

    connect_bd_intf_net [get_bd_intf_pins ${ps_name}/M_AXI_GP0] \
        [get_bd_intf_pins ${axi_name}/S00_AXI]
    connect_bd_intf_net [get_bd_intf_pins ${axi_name}/M00_AXI] \
        [get_bd_intf_pins ${gpio_name}/S_AXI]

    connect_bd_net [get_bd_pins ${ps_name}/FCLK_CLK0] \
        [get_bd_pins ${ps_name}/M_AXI_GP0_ACLK] \
        [get_bd_pins ${axi_name}/ACLK] \
        [get_bd_pins ${axi_name}/S00_ACLK] \
        [get_bd_pins ${axi_name}/M00_ACLK] \
        [get_bd_pins ${gpio_name}/s_axi_aclk] \
        [get_bd_pins ${rst_name}/slowest_sync_clk]
    connect_bd_net [get_bd_pins ${ps_name}/FCLK_RESET0_N] \
        [get_bd_pins ${rst_name}/ext_reset_in]
    connect_bd_net [get_bd_pins ${const_name}/dout] \
        [get_bd_pins ${rst_name}/dcm_locked] \
        [get_bd_pins ${rst_name}/aux_reset_in]
    connect_bd_net [get_bd_pins ${zero_name}/dout] \
        [get_bd_pins ${rst_name}/mb_debug_sys_rst]
    connect_bd_net [get_bd_pins ${rst_name}/interconnect_aresetn] \
        [get_bd_pins ${axi_name}/ARESETN] \
        [get_bd_pins ${axi_name}/S00_ARESETN] \
        [get_bd_pins ${axi_name}/M00_ARESETN]
    connect_bd_net [get_bd_pins ${rst_name}/peripheral_aresetn] \
        [get_bd_pins ${gpio_name}/s_axi_aresetn]

    if {[llength [get_bd_pins -quiet ${gpio_name}/gpio_io_o]] != 1} {
        error "STOP: AXI GPIO gpio_io_o pin absent; check Vivado IP version"
    }
    set out_port [create_bd_port -dir O -from 1 -to 0 $led_port]
    connect_bd_net [get_bd_pins ${gpio_name}/gpio_io_o] $out_port

    set seg [get_bd_addr_segs -quiet ${gpio_name}/S_AXI/Reg]
    if {[llength $seg] != 1} {
        error "STOP: AXI GPIO register segment not found"
    }
    assign_bd_address -offset 0x41200000 -range 64K $seg

    validate_bd_design
    save_bd_design
    ebaz28_verify_gpio_reset_and_clock $ps_name $gpio_name $axi_name $rst_name $const_name $zero_name
    puts "EBAZ28_AXI_GPIO_BD_CREATED_OFFLINE_ONLY"
    puts "PENDING: PS7/DDR equivalence, address map, XDC, synthesis/route/DRC/STA, DTB, cold-recovery"
}

# Read back post-validation connectivity/metadata; this is not physical timing proof.
proc ebaz28_require_shared_net {paths} {
    set net ""
    foreach path $paths {
        set pin [get_bd_pins -quiet $path]
        if {[llength $pin] != 1} {error "STOP: required pin missing: $path"}
        set connected [get_bd_nets -quiet -of_objects $pin]
        if {[llength $connected] != 1} {error "STOP: unconnected pin: $path"}
        if {$net eq ""} {set net $connected}
        if {$net ne $connected} {error "STOP: unexpected net at $path: $connected"}
    }
}
proc ebaz28_verify_gpio_reset_and_clock {ps gpio axi rst one zero} {
    set clocks [list $ps/FCLK_CLK0 $ps/M_AXI_GP0_ACLK $axi/ACLK $axi/S00_ACLK $axi/M00_ACLK $gpio/s_axi_aclk $rst/slowest_sync_clk]
    ebaz28_require_shared_net $clocks
    set hz [get_property CONFIG.FREQ_HZ [get_bd_pins $ps/FCLK_CLK0]]
    if {![string is integer -strict $hz] || $hz <= 0} {error "STOP: invalid FCLK0 metadata: $hz"}
    foreach path $clocks {
        set actual [get_property CONFIG.FREQ_HZ [get_bd_pins $path]]
        if {$actual ne $hz} {error "STOP: AXI clock metadata mismatch at $path: $actual vs $hz"}
        puts [list EBAZ28_CLOCK $path $actual]
    }
    foreach {path expected} [list $ps/FCLK_RESET0_N ACTIVE_LOW $rst/ext_reset_in ACTIVE_LOW $rst/aux_reset_in ACTIVE_LOW $rst/mb_debug_sys_rst ACTIVE_HIGH $rst/interconnect_aresetn ACTIVE_LOW $rst/peripheral_aresetn ACTIVE_LOW $gpio/s_axi_aresetn ACTIVE_LOW] {
        set actual [get_property CONFIG.POLARITY [get_bd_pins $path]]
        if {$actual ne $expected} {error "STOP: reset polarity mismatch at $path: $actual"}
        puts [list EBAZ28_RESET_POLARITY $path $actual]
    }
    ebaz28_require_shared_net [list $ps/FCLK_RESET0_N $rst/ext_reset_in]
    ebaz28_require_shared_net [list $one/dout $rst/dcm_locked $rst/aux_reset_in]
    ebaz28_require_shared_net [list $zero/dout $rst/mb_debug_sys_rst]
    ebaz28_require_shared_net [list $rst/interconnect_aresetn $axi/ARESETN $axi/S00_ARESETN $axi/M00_ARESETN]
    ebaz28_require_shared_net [list $rst/peripheral_aresetn $gpio/s_axi_aresetn]
    foreach {cell key expected} [list $one CONFIG.CONST_VAL 1 $zero CONFIG.CONST_VAL 0 $rst CONFIG.C_EXT_RESET_HIGH 0 $rst CONFIG.C_AUX_RESET_HIGH 0 $gpio CONFIG.C_GPIO_WIDTH 2 $gpio CONFIG.C_ALL_OUTPUTS 1 $gpio CONFIG.C_ALL_INPUTS 0 $gpio CONFIG.C_IS_DUAL 0 $gpio CONFIG.C_DOUT_DEFAULT 0x00000003 $gpio CONFIG.C_INTERRUPT_PRESENT 0] {
        set actual [get_property $key [get_bd_cells $cell]]
        if {$actual ne $expected} {error "STOP: IP configuration mismatch at $cell $key: $actual"}
    }
    puts "EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS FCLK0_HZ=$hz (BD ONLY)"
    return $hz
}
