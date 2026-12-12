source [file join [file dirname [info script]] route_guard.tcl]
set n 0
proc check {name script want} {
    global n
    set rc [catch {uplevel 1 $script} msg]
    if {$rc != $want} {error "FAIL $name: $rc $msg"}
    incr n
    puts "PASS $name"
}
check fully_routed {ebaz28_check_route_flags 1 1 0} 0
check unplaced {ebaz28_check_route_flags 0 1 0} 1
check unrouted {ebaz28_check_route_flags 1 0 0} 1
check route_errors {ebaz28_check_route_flags 1 1 1} 1
check missing_route_flag {ebaz28_check_route_flags 1 {} 0} 1
check setup_positive {ebaz28_check_route_slack setup 14.095} 0
check hold_positive {ebaz28_check_route_slack hold 0.045} 0
check slack_zero {ebaz28_check_route_slack hold 0.000} 0
check slack_negative {ebaz28_check_route_slack setup -0.001} 1
check slack_missing {ebaz28_check_route_slack hold {}} 1
check slack_inf {ebaz28_check_route_slack setup INF} 1
check slack_nan {ebaz28_check_route_slack hold NaN} 1
puts "EBAZ28_ROUTE_GUARD_TEST_PASS ($n tests; pure Tcl, no Vivado)"
