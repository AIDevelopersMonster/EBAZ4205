# Mock BD objects: no Vivado or real hardware is accessed.
source [file join [file dirname [info script]] gpio_clock_guard.tcl]
set source ps/FCLK_CLK0
set inputs {ps/M_AXI_GP0_ACLK axi/ACLK axi/S00_ACLK axi/M00_ACLK gpio/s_axi_aclk rst/slowest_sync_clk}
set pins [linsert $inputs 0 $source]
proc fixture {} {
    global source inputs pins net direction freq exists
    foreach a {net direction freq exists} {array unset $a}
    foreach p $pins {
        set exists($p) 1
        set net($p) /fclk0
        set direction($p) I
        set freq($p) 50000000
    }
    set direction($source) O
}
proc get_bd_pins {args} {
    global exists
    set p [lindex $args end]
    if {![info exists exists($p)] || !$exists($p)} {return {}}
    return [list $p]
}
proc get_bd_nets {args} {
    global net
    set p [lindex $args end]
    return $net($p)
}
proc get_property {args} {
    global direction freq
    set p [lindex $args end]
    switch -- [lindex $args end-1] {
        DIR {return $direction($p)}
        CONFIG.FREQ_HZ {
            if {[info exists freq($p)]} {return $freq($p)}
            return ""
        }
        default {error "unexpected mock property: $args"}
    }
}
set count 0
proc check {name changes expect_error pattern} {
    global count net direction freq exists
    fixture
    eval $changes
    set rc [catch {ebaz28_verify_gpio_clocks ps gpio axi rst} msg]
    if {$rc != $expect_error || ![string match $pattern $msg]} {
        error "FAIL $name: rc=$rc msg=$msg"
    }
    incr count
    puts "PASS $name"
}
check explicit_all {} 0 50000000
check scientific_source {set freq(ps/FCLK_CLK0) 5e+07} 0 50000000
check scientific_sink {set freq(axi/ACLK) 5e+07} 0 50000000
check decimal_sink {set freq(gpio/s_axi_aclk) 50000000.0} 0 50000000
check factory_125mhz {foreach p $::pins {set freq($p) 125000000}; set freq(ps/FCLK_CLK0) 1.25e+08} 0 125000000
check different_scientific {set freq(axi/ACLK) 5.0000001e+07} 1 {*metadata mismatch*}
check invalid_sink {set freq(axi/ACLK) bad} 1 {*metadata mismatch*}
check fractional_source {set freq(ps/FCLK_CLK0) 50000000.5} 1 {*invalid FCLK0 metadata*}
check nonfinite_source {set freq(ps/FCLK_CLK0) 1e999} 1 {*invalid FCLK0 metadata*}
check fractional_sink {set freq(axi/ACLK) 50000000.5} 1 {*metadata mismatch*}
check zero_sink {set freq(axi/ACLK) 0} 1 {*metadata mismatch*}
# Exact baseline equality must also work for the reopened FCLK3.
if {[ebaz28_normalize_clock_hz 2.5e+07] != 25000000} {error "FAIL FCLK3 baseline"}
puts "PASS FCLK3 baseline scientific format"
check observed_aclk_empty {set freq(axi/ACLK) ""} 0 50000000
check all_interconnect_metadata_absent {unset freq(axi/ACLK) freq(axi/S00_ACLK) freq(axi/M00_ACLK)} 0 50000000
check all_inputs_metadata_absent {foreach p $::inputs {unset freq($p)}} 0 50000000
check contradictory_metadata {set freq(axi/ACLK) 10000000} 1 {*metadata mismatch*}
check contradictory_other_input {set freq(gpio/s_axi_aclk) 100000000} 1 {*metadata mismatch*}
check no_source_metadata {unset freq(ps/FCLK_CLK0)} 1 {*invalid FCLK0 metadata*}
check zero_source {set freq(ps/FCLK_CLK0) 0} 1 {*invalid FCLK0 metadata*}
check malformed_source {set freq(ps/FCLK_CLK0) bad} 1 {*invalid FCLK0 metadata*}
check wrong_source_dir {set direction(ps/FCLK_CLK0) I} 1 {*not an output*}
check wrong_input_dir {set direction(axi/ACLK) O} 1 {*expected clock input*}
check missing_pin {set exists(axi/ACLK) 0} 1 {*required pin missing*}
check unconnected {set net(axi/ACLK) {}} 1 {*unconnected or ambiguous*}
check ambiguous_net {set net(axi/ACLK) {/fclk0 /other}} 1 {*unconnected or ambiguous*}
check wrong_net {set net(axi/ACLK) /other; unset freq(axi/ACLK)} 1 {*unexpected net*}
puts "EBAZ28_GPIO_CLOCK_GUARD_TEST_PASS ($count tests; mocked BD, no Vivado)"
