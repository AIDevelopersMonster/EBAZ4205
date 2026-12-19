# Usage: tclsh test_factory125_bitstream_report_guard.tcl <reviewed-route-reports>
source [file join [file dirname [info script]] factory125_bitstream_report_guard.tcl]
if {$argc != 1} {error "Supply reviewed route report directory"}
set reports [lindex $argv 0]
set args_ok {}
foreach name {timing_summary check_timing methodology drc status clock_interaction} {
    lappend args_ok [ebaz28_read_report [file join $reports route_${name}.rpt]]
}
ebaz28_check_factory125_bit_reports {*}$args_ok
set count 1
foreach {index before after} {
    0 1.335 -0.001
    0 3.020 -0.001
    1 {unconstrained_internal_endpoints (0)} {unconstrained_internal_endpoints (1)}
    1 {ebaz28_led_o[1]} {other_port}
    2 {Checks found: 2} {Checks found: 3}
    3 {Checks found: 0} {Checks found: 1}
    4 {fully routed nets............. :        1043} {fully routed nets............. :        1042}
    5 {8.00  Clean} {8.00  Unsafe}
} {
    set changed $args_ok
    set original [lindex $changed $index]
    set mutated [string map [list $before $after] $original]
    if {$mutated eq $original} {error "Invalid test fixture: mutation did not change report"}
    lset changed $index $mutated
    if {![catch {ebaz28_check_factory125_bit_reports {*}$changed}]} {error "Mutated report accepted: $before"}
    incr count
}
ebaz28_factory125_check_route_flags 1 1 0
incr count
foreach bad {{0 1 0} {1 0 0} {1 1 1} {bogus 1 0}} {
    if {![catch {ebaz28_factory125_check_route_flags {*}$bad}]} {error "Bad route flags accepted: $bad"}
    incr count
}
puts "PASS: $count reviewed-report and route-flag tests"
