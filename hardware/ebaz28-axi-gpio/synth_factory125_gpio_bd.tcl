# EBAZ-28.2R FACTORY_125: regenerate/synthesize the reviewed FC BD COPY.
# No BD reconstruction, implementation, bitstream, or target access.
proc ebaz28_read_text {path} {
    set f [open $path r]
    try {return [read $f]} finally {close $f}
}
proc ebaz28_check_synth_result {progress status} {
    if {$progress ne "100%" || ![string match -nocase "*synth_design*complete*" $status] || [regexp -nocase {error|fail|cancel} $status]} {
        error "STOP: synthesis not successful: progress=$progress status=$status"
    }
}
proc factory125_read_snapshot {path} {
    set f [open $path r]
    set d [dict create]
    try {
        while {[gets $f line] >= 0} {
            if {[string trim $line] eq ""} {continue}
            if {[llength $line] != 2} {error "STOP: bad snapshot entry"}
            lassign $line k v
            if {![string match CONFIG.* $k] || [dict exists $d $k]} {error "STOP: bad/duplicate snapshot property $k"}
            dict set d $k $v
        }
    } finally {close $f}
    if {[dict size $d] != 878} {error "STOP: reviewed snapshot size differs"}
    return $d
}
proc factory125_check_snapshot {ps expected out name} {
    set actual [dict create]
    set f [open [file join $out $name] w]
    foreach k [lsort [list_property $ps]] {
        if {[string match CONFIG.* $k]} {
            set v [get_property $k $ps]
            dict set actual $k $v
            puts $f [list $k $v]
        }
    }
    close $f
    set changes {}
    set f [open [file join $out "$name.diff"] w]
    foreach k [lsort -unique [concat [dict keys $expected] [dict keys $actual]]] {
        if {![dict exists $actual $k] || ![dict exists $expected $k]} {
            lappend changes $k
            puts $f [list $k PROPERTY_SET_DIFF]
        } elseif {[dict get $actual $k] ne [dict get $expected $k]} {
            lappend changes $k
            puts $f [list $k [dict get $expected $k] [dict get $actual $k]]
        }
    }
    close $f
    if {[llength $changes]} {error "STOP: reopened PS7 differs from reviewed snapshot: $changes"}
    puts [list FACTORY125_PS7_SNAPSHOT_MATCH $name [dict size $actual]]
}
proc factory125_check_bd {bd out} {
    open_bd_design $bd
    set ps processing_system7_0
    set cell [get_bd_cells -quiet $ps]
    if {[llength $cell] != 1 || ![string match "*processing_system7:5.5" [get_property VLNV $cell]]} {error "STOP: wrong PS7 cell"}
    set expected [factory125_read_snapshot [file join $out fc_evidence factory_clock_after_validate.tcllist]]
    factory125_check_snapshot $cell $expected $out ps7_reopened.tcllist
    validate_bd_design
    factory125_check_snapshot $cell $expected $out ps7_revalidated.tcllist
    source [file join $::ebaz28_synth_script_dir add_axi_gpio_to_ps7.tcl]
    set hz [ebaz28_verify_gpio_reset_and_clock $ps ebaz28_axi_gpio ebaz28_axi_interconnect ebaz28_axi_reset ebaz28_locked ebaz28_debug_inactive]
    if {$hz != 125000000} {error "STOP: factory AXI clock is not 125 MHz"}
    set f3 [get_property CONFIG.FREQ_HZ [get_bd_pins $ps/FCLK_CLK3]]
    # FCLK3 is not on the AXI bus. Accept Vivado's documented rounded metadata
    # only within 1 Hz of the reviewed value, never a different clock domain.
    if {![string is double -strict $f3] || abs($f3-41666668)>1.0} {error "STOP: unexpected FCLK3 $f3"}
    puts "FACTORY125_BD_CLOCK_GATE_PASS FCLK0_HZ=$hz FCLK3_HZ=$f3"
    save_bd_design
    close_bd_design [current_bd_design]
}
proc ebaz28_synth_saved_bd {xpr bd out} {
    set xpr [file normalize $xpr]
    set bd [file normalize $bd]
    set out [file normalize $out]
    set project_dir [file dirname $xpr]
    if {![string match SY125_* [file tail [file dirname $project_dir]]] || ![string equal -nocase [file dirname $out] [file dirname $project_dir]]} {
        error "STOP: require isolated SY125_ work directory"
    }
    foreach f [list $xpr $bd] {
        if {![file isfile $f]} {error "STOP: missing copied project source $f"}
    }
    if {![file isdirectory $out]} {error "STOP: report directory must exist"}
    open_project $xpr
    if {![string equal -nocase [file normalize [get_property DIRECTORY [current_project]]] $project_dir]} {
        error "STOP: project directory is not the expected copy"
    }
    if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: unexpected FPGA part"}
    set top [get_property TOP [get_filesets sources_1]]
    if {$top ne "ps7_reference_bd_wrapper"} {error "STOP: unexpected HDL top: $top"}
    set bd_found 0
    set wrapper_found 0
    foreach f [get_files -quiet -of_objects [get_filesets sources_1]] {
        set path [file normalize [get_property NAME $f]]
        if {[string equal -nocase $path $bd]} {set bd_found 1}
        if {[file rootname [file tail $path]] eq $top && [file extension $path] in {.v .sv .vhd}} {
            if {![file isfile $path] || [string first [string tolower "$project_dir/"] [string tolower $path]] != 0} {
                error "STOP: wrapper is missing or outside project copy: $path"
            }
            incr wrapper_found
            puts [list EBAZ28_SYNTH_WRAPPER $path]
        }
    }
    if {!$bd_found || $wrapper_found != 1} {error "STOP: expected copied BD and exactly one wrapper"}
    set xdc_found 0
    set reference_xdc [file join $::ebaz28_synth_script_dir ebaz28_leds_reference.xdc]
    foreach f [get_files -quiet -of_objects [get_filesets constrs_1]] {
        set path [file normalize [get_property NAME $f]]
        if {[file tail $path] eq "ebaz28_leds_reference.xdc"} {
            if {![file isfile $path] || [ebaz28_read_text $path] ne [ebaz28_read_text $reference_xdc]} {
                error "STOP: LED XDC missing or differs from reference"
            }
            incr xdc_found
            puts [list EBAZ28_SYNTH_XDC $path]
        }
    }
    if {$xdc_found != 1} {error "STOP: expected exactly one LED XDC"}
    set run [get_runs -quiet synth_1]
    if {[llength $run] != 1} {error "STOP: synth_1 missing"}
    # Regenerate outputs only inside this verified project copy.
    set bd_obj [get_files -quiet $bd]
    if {[llength $bd_obj] != 1} {error "STOP: copied BD source missing"}
    factory125_check_bd $bd $out
    # Abort if existing run directories or generated source files point into
    # other work trees. Shared reference XDC is read-only and checked above.
    foreach r [get_runs] {
        set path [file normalize [get_property DIRECTORY $r]]
        if {[string first [string tolower "$project_dir/"] [string tolower "$path/"]] != 0} {
            error "STOP: run outside copy: $r $path"
        }
    }
    foreach f [get_files -all -quiet] {
        set path [file normalize [get_property NAME $f]]
        if {[file tail $path] eq "ebaz28_leds_reference.xdc"} {continue}
        if {[string first [string tolower "$project_dir/"] [string tolower $path]] != 0} {
            error "STOP: source outside copy: $path"
        }
    }
    generate_target -force all $bd_obj
    reset_run synth_1
    puts "FACTORY125_IP_REGENERATION_PASS"
    puts "EBAZ28_SYNTH_INPUT_GATE_PASS (FACTORY_125 REVIEWED BD COPY)"
    update_compile_order -fileset sources_1
    launch_runs synth_1 -jobs 4
    wait_on_run synth_1
    set progress [get_property PROGRESS $run]
    set status [get_property STATUS $run]
    puts [list EBAZ28_SYNTH_RUN_STATUS $progress $status]
    ebaz28_check_synth_result $progress $status
    open_run synth_1
    foreach {name period} {clk_fpga_0 8.0 clk_fpga_3 24.0} {
        set clk [get_clocks -quiet $name]
        if {[llength $clk] != 1} {error "STOP: expected synthesized clock $name"}
        set actual [get_property PERIOD $clk]
        if {![string is double -strict $actual] || abs($actual-$period)>0.00001} {error "STOP: unexpected clock period $name $actual"}
        puts [list FACTORY125_SYNTH_CLOCK $name $actual]
    }
    foreach bit {0 1} {
        set name [format {ebaz28_led_o[%d]} $bit]
        set port [get_ports -quiet $name]
        if {[llength $port] != 1 || [get_property DIRECTION $port] ne "OUT"} {
            error "STOP: expected synthesized LED output $name"
        }
        puts [list EBAZ28_SYNTH_LED_PORT $name [get_property -quiet PACKAGE_PIN $port] [get_property -quiet IOSTANDARD $port]]
    }
    report_utilization -hierarchical -file [file join $out synth_utilization.rpt]
    report_clocks -file [file join $out synth_clocks.rpt]
    report_io -file [file join $out synth_io.rpt]
    report_timing_summary -file [file join $out synth_timing_summary.rpt]
    check_timing -verbose -file [file join $out synth_check_timing.rpt]
    write_checkpoint [file join $out ebaz28_synth_private.dcp]
    close_project
    puts "EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE (NO IMPLEMENTATION/BITSTREAM/DEVICE PROGRAMMING)"
    puts "REVIEW: utilization, clocks, IO, estimated timing; no final STA or hardware PASS"
}
set ebaz28_synth_script_dir [file dirname [file normalize [info script]]]
if {[info exists ::ebaz28_synth_test_mode] && $::ebaz28_synth_test_mode} {return}
if {$argc != 3} {error "Usage: synth_saved_gpio_bd.tcl copied.xpr copied.bd report_dir"}
ebaz28_synth_saved_bd {*}$argv
