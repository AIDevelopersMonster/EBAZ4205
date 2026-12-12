# EBAZ-28.2: inspect a saved experimental BD after the PS7 snapshot gate stopped.
# No set_property, validate, save, generation, synthesis or hardware access.
# Arguments: copied.xpr copied.bd report_dir
proc read_snapshot {path} {
    set fd [open $path r]
    set text [read $fd]
    close $fd
    return [dict create {*}$text]
}
proc value_of {d key} {
    if {[dict exists $d $key]} {return [dict get $d $key]}
    return "__MISSING__"
}
proc show_properties {obj keys} {
    set available [list_property $obj]
    foreach key $keys {
        if {$key in $available} {
            puts [list PROPERTY $obj $key [get_property $key $obj]]
        } else {
            puts [list PROPERTY $obj $key UNAVAILABLE]
        }
    }
}
proc show_pin {path} {
    set pin [get_bd_pins -quiet $path]
    if {[llength $pin] != 1} {puts [list PIN $path MISSING]; return}
    set nets [get_bd_nets -quiet -of_objects $pin]
    puts [list PIN $path NETS $nets]
    show_properties $pin {DIR TYPE CONFIG.POLARITY CONFIG.FREQ_HZ CONFIG.DEFAULT_VALUE}
}
if {$argc != 3} {error "Usage: copied.xpr copied.bd report_dir"}
lassign $argv xpr bd out
set before [read_snapshot [file join $out ps7_before.tcllist]]
set after [read_snapshot [file join $out ps7_after.tcllist]]
set n 0
puts "=== PS7 SNAPSHOT DELTA (RAW STRINGS) ==="
foreach key [lsort -unique [concat [dict keys $before] [dict keys $after]]] {
    set a [value_of $before $key]
    set b [value_of $after $key]
    if {$a ne $b} {
        puts [list PS7_DELTA $key $a $b]
        incr n
    }
}
puts "PS7_DELTA_COUNT=$n"
open_project $xpr
open_bd_design $bd
puts "=== SAVED GPIO AND RESET CONFIG ==="
set gpio [get_bd_cells ebaz28_axi_gpio]
set rst [get_bd_cells ebaz28_axi_reset]
show_properties $gpio {
    VLNV CONFIG.C_GPIO_WIDTH CONFIG.C_ALL_INPUTS CONFIG.C_ALL_OUTPUTS
    CONFIG.C_IS_DUAL CONFIG.C_DOUT_DEFAULT CONFIG.C_TRI_DEFAULT
    CONFIG.C_INTERRUPT_PRESENT
}
show_properties $rst {
    VLNV CONFIG.C_EXT_RESET_HIGH CONFIG.C_AUX_RESET_HIGH
    CONFIG.C_EXT_RST_WIDTH CONFIG.C_AUX_RST_WIDTH
}
puts "=== RESET AND CLOCK CONNECTIONS ==="
foreach path {
    processing_system7_0/FCLK_CLK0
    processing_system7_0/FCLK_RESET0_N
    processing_system7_0/M_AXI_GP0_ACLK
    ebaz28_axi_reset/slowest_sync_clk
    ebaz28_axi_reset/ext_reset_in
    ebaz28_axi_reset/aux_reset_in
    ebaz28_axi_reset/mb_debug_sys_rst
    ebaz28_axi_reset/dcm_locked
    ebaz28_axi_reset/interconnect_aresetn
    ebaz28_axi_reset/peripheral_aresetn
    ebaz28_axi_gpio/s_axi_aclk
    ebaz28_axi_gpio/s_axi_aresetn
    ebaz28_axi_gpio/gpio_io_o
} {show_pin $path}
puts "=== LED PORT ==="
set led [get_bd_ports -quiet ebaz28_led_o]
if {[llength $led] == 1} {
    show_properties $led {DIR LEFT RIGHT}
    puts [list LED_NETS [get_bd_nets -quiet -of_objects $led]]
} else {puts "LED_PORT_MISSING"}
puts "=== ADDRESS MAP ==="
foreach seg [get_bd_addr_segs -quiet -of_objects [get_bd_addr_spaces processing_system7_0/Data]] {
    show_properties $seg {OFFSET RANGE}
}
close_project
puts "EBAZ28_SAVED_BD_INSPECTION_COMPLETE (NO DESIGN CHANGES)"
