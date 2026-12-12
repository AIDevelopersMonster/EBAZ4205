source [file join [file dirname [info script]] ps7_gpio_guard.tcl]
set freq CONFIG.PCW_M_AXI_GP0_FREQMHZ
set before [list [list $freq 10] {CONFIG.PCW_USE_M_AXI_GP0 1} {CONFIG.PCW_DDR_RAM_HIGHADDR 0x0FFFFFFF} {CONFIG.PCW_ACT_FPGA0_PERIPHERAL_FREQMHZ 50.000000} {CONFIG.PCW_MIO_TREE_SIGNALS {cs#gpio[1]}}]
set after [lreplace $before 0 0 [list $freq 50]]
set count 0
proc check {name script expect_error} {
    global count
    set rc [catch {uplevel 1 $script} result]
    if {$rc != $expect_error} {error "FAIL $name: $result"}
    incr count
    puts "PASS $name"
}
check unchanged_strict {ebaz28_ps7_gpio_delta $before $before 0} 0
check exact_reference_delta {ebaz28_ps7_gpio_delta $before $after 1} 0
check same_50_reference {ebaz28_ps7_gpio_delta $after $after 1} 0
check strict_disallows_delta {ebaz28_ps7_gpio_delta $before $after 0} 1
check wrong_freq {ebaz28_ps7_gpio_delta $before [lreplace $before 0 0 [list $freq 49]] 1} 1
check unchanged_10_reference {ebaz28_ps7_gpio_delta $before $before 1} 1
check changed_ddr {ebaz28_ps7_gpio_delta $before [lreplace $after 2 2 {CONFIG.PCW_DDR_RAM_HIGHADDR 0x1FFFFFFF}] 1} 1
check changed_fclk {ebaz28_ps7_gpio_delta $before [lreplace $after 3 3 {CONFIG.PCW_ACT_FPGA0_PERIPHERAL_FREQMHZ 25.000000}] 1} 1
check changed_mio {ebaz28_ps7_gpio_delta $before [lreplace $after 4 4 {CONFIG.PCW_MIO_TREE_SIGNALS {gpio[0]#gpio[1]}}] 1} 1
check missing_property {ebaz28_ps7_gpio_delta $before [lrange $after 0 3] 1} 1
check extra_property {ebaz28_ps7_gpio_delta $before [concat $after {{CONFIG.EXTRA 1}}] 1} 1
check order_independent {ebaz28_ps7_gpio_delta $after [lreverse $after] 1} 0
check format_not_whitelisted {ebaz28_ps7_gpio_delta $before [lreplace $after 3 3 {CONFIG.PCW_ACT_FPGA0_PERIPHERAL_FREQMHZ 50.0}] 1} 1
puts "EBAZ28_PS7_GPIO_GUARD_TEST_PASS ($count tests; pure Tcl, no Vivado)"
