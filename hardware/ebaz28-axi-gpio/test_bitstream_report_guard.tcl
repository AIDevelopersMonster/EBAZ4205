# Run with tclsh test_bitstream_report_guard.tcl path-to-reviewed-reports.
source [file join [file dirname [info script]] bitstream_report_guard.tcl]
if {$argc != 1} {error "Usage: test_bitstream_report_guard.tcl report_dir"}
set reports [lindex $argv 0]
set data {}
foreach name {route_timing_summary.rpt route_check_timing.rpt route_methodology.rpt route_drc.rpt} {
    lappend data [ebaz28_read_report [file join $reports $name]]
}
set n 0
proc check {name index old new want} {
    global data n
    set trial $data
    if {$index >= 0} {
        set original [lindex $trial $index]
        if {[string first $old $original] < 0} {error "FAIL $name: missing mutation target"}
        lset trial $index [string map [list $old $new] $original]
    }
    set rc [catch {ebaz28_check_bit_reports {*}$trial} msg]
    if {$rc != $want} {error "FAIL $name: rc=$rc $msg"}
    incr n
    puts "PASS $name"
}
check actual_reports -1 {} {} 0
check changed_setup 0 12.385 -0.001 1
check changed_hold 0 0.050 -0.001 1
check changed_pulse 0 9.020 -0.001 1
check missing_pass 0 {All user specified timing constraints are met.} {Constraints unknown.} 1
check internal_unconstrained 1 {checking unconstrained_internal_endpoints (0)} {checking unconstrained_internal_endpoints (1)} 1
check missing_clock 1 {checking no_clock (0)} {checking no_clock (1)} 1
check extra_output 1 {checking no_output_delay (2)} {checking no_output_delay (3)} 1
check wrong_output 1 {ebaz28_led_o[1]} other_port 1
check changed_methodology 2 {Checks found: 2} {Checks found: 3} 1
check changed_rule 2 {TIMING-18#2 Warning} {TIMING-99#2 Warning} 1
check drc_violation 3 {Checks found: 0} {Checks found: 1} 1
puts "EBAZ28_BIT_REPORT_GUARD_TEST_PASS ($n tests; actual report text and mutations; no Vivado)"
