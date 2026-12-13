# Specific to the reviewed EBAZ-28.2 routed GPIO candidate, not a generic STA parser.
proc ebaz28_read_report {path} {
    set f [open $path r]
    try {return [read $f]} finally {close $f}
}
proc ebaz28_check_bit_reports {timing checks methodology drc} {
    if {![regexp -line {^[ \t]*12\.385[ \t]+0\.000[ \t]+0[ \t]+1193[ \t]+0\.050[ \t]+0\.000[ \t]+0[ \t]+1193[ \t]+9\.020[ \t]+0\.000[ \t]+0[ \t]+608[ \t]*$} $timing] || [string first {All user specified timing constraints are met.} $timing] < 0} {
        error "STOP: post-route timing summary differs from reviewed candidate"
    }
    foreach {label count} {no_clock 0 constant_clock 0 pulse_width_clock 0 unconstrained_internal_endpoints 0 no_input_delay 0 no_output_delay 2 multiple_clock 0 generated_clocks 0 loops 0 partial_input_delay 0 partial_output_delay 0 latch_loops 0} {
        if {![regexp "checking $label \\($count\\)" $checks]} {error "STOP: unexpected timing check $label"}
    }
    foreach port {{ebaz28_led_o[0]} {ebaz28_led_o[1]}} {
        if {[lsearch -exact [split $checks "\n"] $port] < 0 || [string first "An output delay is missing on $port relative to" $methodology] < 0} {
            error "STOP: expected LED-only output-delay exception not found: $port"
        }
    }
    if {![regexp -line {^[ \t]*Checks found:[ \t]+2[ \t]*$} $methodology] || ![regexp -line {^TIMING-18#1 Warning[ \t]*$} $methodology] || ![regexp -line {^TIMING-18#2 Warning[ \t]*$} $methodology]} {
        error "STOP: unexpected methodology results"
    }
    if {![regexp -line {^[ \t]*Checks found:[ \t]+0[ \t]*$} $drc]} {error "STOP: DRC not clean"}
    puts "EBAZ28_BIT_REPORT_GUARD_PASS (REVIEWED CANDIDATE ONLY)"
}
