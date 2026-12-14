# Read-only BD connectivity and clock-metadata checks (Vivado UG994).
# FREQ_HZ is mandatory for output clocks, not for each connected input.
proc ebaz28_normalize_clock_hz {raw} {
    # Accept equivalent decimal/scientific formats, not missing, fractional,
    # non-finite or non-positive frequency metadata.
    if {![regexp {^[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?$} $raw]} {
        error "invalid frequency: $raw"
    }
    if {[catch {expr {double($raw)}} hz] ||
        $hz <= 0.0 || $hz > 10000000000.0 || $hz != floor($hz)} {
        error "invalid frequency: $raw"
    }
    return [expr {wide($hz)}]
}

proc ebaz28_require_shared_net {paths} {
    set net ""
    foreach path $paths {
        set pin [get_bd_pins -quiet $path]
        if {[llength $pin] != 1} {error "STOP: required pin missing: $path"}
        set connected [get_bd_nets -quiet -of_objects $pin]
        if {[llength $connected] != 1} {error "STOP: unconnected or ambiguous pin: $path"}
        if {$net eq ""} {set net $connected}
        if {$net ne $connected} {error "STOP: unexpected net at $path: $connected"}
    }
    if {$net eq ""} {error "STOP: empty net check"}
    return $net
}

proc ebaz28_verify_gpio_clocks {ps gpio axi rst} {
    set source $ps/FCLK_CLK0
    set inputs [list $ps/M_AXI_GP0_ACLK $axi/ACLK $axi/S00_ACLK $axi/M00_ACLK $gpio/s_axi_aclk $rst/slowest_sync_clk]
    set net [ebaz28_require_shared_net [linsert $inputs 0 $source]]
    set pin [get_bd_pins $source]
    if {[get_property DIR $pin] ne "O"} {error "STOP: FCLK0 is not an output: $source"}
    set raw [get_property CONFIG.FREQ_HZ $pin]
    if {[catch {ebaz28_normalize_clock_hz $raw} hz]} {error "STOP: invalid FCLK0 metadata: $raw"}
    puts [list EBAZ28_CLOCK $source $hz SOURCE]
    foreach path $inputs {
        set pin [get_bd_pins $path]
        if {[get_property DIR $pin] ne "I"} {error "STOP: expected clock input: $path"}
        set actual [get_property -quiet CONFIG.FREQ_HZ $pin]
        if {$actual eq ""} {
            # Missing input metadata is not a zero or different frequency.
            # All listed pins were already proven to share the source net.
            puts [list EBAZ28_CLOCK $path $hz INHERITED_FROM_NET INPUT_METADATA_ABSENT]
        } elseif {[catch {ebaz28_normalize_clock_hz $actual} normalized] || $normalized != $hz} {
            error "STOP: AXI clock metadata mismatch at $path: $actual vs $hz"
        } else {
            puts [list EBAZ28_CLOCK $path $actual INPUT_METADATA_MATCH]
        }
    }
    puts [list EBAZ28_CLOCK_SHARED_NET_PASS $net FCLK0_HZ=$hz]
    return $hz
}
