# Pure Tcl guards for the preliminary offline implementation gate.
proc ebaz28_check_route_flags {placed routed errors} {
    if {$placed ne "1" || $routed ne "1" || $errors ne "0"} {
        error "STOP: incomplete/invalid routing: placed=$placed routed=$routed errors=$errors"
    }
}
proc ebaz28_check_route_slack {label slack} {
    if {![regexp {^[+-]?[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$} $slack] || $slack < 0.0} {
        error "STOP: $label slack negative or unknown: $slack"
    }
}
