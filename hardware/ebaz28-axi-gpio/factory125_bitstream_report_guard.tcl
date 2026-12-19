# Specific to the reviewed EBAZ-28.2R FACTORY_125 routed GPIO candidate, not a generic STA parser.
proc ebaz28_read_report {path} {
    set f [open $path r]
    try {return [read $f]} finally {close $f}
}
proc ebaz28_check_factory125_bit_reports {timing checks methodology drc route interaction} {
    if {![regexp -line {^[ \t]*1\.335[ \t]+0\.000[ \t]+0[ \t]+1193[ \t]+0\.050[ \t]+0\.000[ \t]+0[ \t]+1193[ \t]+3\.020[ \t]+0\.000[ \t]+0[ \t]+608[ \t]*$} $timing] || [string first {All user specified timing constraints are met.} $timing] < 0} {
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
    foreach {label count} {{routable nets} 1043 {fully routed nets} 1043 {nets with routing errors} 0} {
        if {![regexp -line [format {^[ \t]*# of %s\.+[ \t]*:[ \t]*%s[ \t]*:[ \t]*$} $label $count] $route]} {
            error "STOP: route count differs: $label"
        }
    }
    set pairs [regexp -all -inline -line {^[ \t]*clk_fpga_[0-9]+[ \t]+clk_fpga_[0-9]+[^\n]*$} $interaction]
    if {[llength $pairs] != 1 || ![regexp {^[ \t]*clk_fpga_0[ \t]+clk_fpga_0[ \t]+rise - rise[ \t]+1\.34[ \t]+0\.00[ \t]+0[ \t]+1193[ \t]+8\.00[ \t]+Clean[ \t]+Timed[ \t]*$} [lindex $pairs 0]]} {
        error "STOP: clock interaction differs from reviewed candidate"
    }
    puts "EBAZ28_FACTORY125_BIT_REPORT_GUARD_PASS (REVIEWED CANDIDATE ONLY)"
}

proc ebaz28_factory125_check_route_flags {placed routed errors} {
    foreach x [list $placed $routed $errors] {
        if {![string is boolean -strict $x]} {error "STOP: invalid route boolean"}
    }
    if {!$placed || !$routed || $errors} {error "STOP: design not cleanly routed"}
}
