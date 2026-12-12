# Pure Tcl: exact CONFIG delta guard, no Vivado dependencies.
proc ebaz28_ps7_gpio_delta {before after allow_reference} {
    set a [dict create]
    set b [dict create]
    foreach pair $before {dict set a [lindex $pair 0] [lindex $pair 1]}
    foreach pair $after {dict set b [lindex $pair 0] [lindex $pair 1]}
    set delta {}
    foreach key [lsort -unique [concat [dict keys $a] [dict keys $b]]] {
        if {![dict exists $a $key] || ![dict exists $b $key]} {
            error "STOP: PS7 CONFIG property set changed: $key"
        }
        set old [dict get $a $key]
        set new [dict get $b $key]
        if {$old ne $new} {lappend delta [list $key $old $new]}
    }
    set freq CONFIG.PCW_M_AXI_GP0_FREQMHZ
    if {$allow_reference} {
        if {![dict exists $b $freq] || [dict get $b $freq] ne "50"} {
            error "STOP: reference GP0 frequency is not 50 MHz"
        }
        if {$delta eq [list [list $freq 10 50]]} {return $delta}
    }
    if {[llength $delta]} {error "STOP: unexpected PS7 CONFIG changes: $delta"}
    return $delta
}
