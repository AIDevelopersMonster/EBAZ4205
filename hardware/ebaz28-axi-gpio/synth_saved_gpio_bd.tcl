# EBAZ-28.2: synthesize an existing BD-only PASS project COPY, offline only.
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
proc ebaz28_synth_saved_bd {xpr bd out} {
    set xpr [file normalize $xpr]
    set bd [file normalize $bd]
    set out [file normalize $out]
    set project_dir [file dirname $xpr]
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
    puts "EBAZ28_SYNTH_INPUT_GATE_PASS (EXISTING COPIED BD)"
    update_compile_order -fileset sources_1
    launch_runs synth_1 -jobs 4
    wait_on_run synth_1
    set progress [get_property PROGRESS $run]
    set status [get_property STATUS $run]
    puts [list EBAZ28_SYNTH_RUN_STATUS $progress $status]
    ebaz28_check_synth_result $progress $status
    open_run synth_1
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
    puts "EBAZ28_SYNTH_ONLY_COMPLETE (NO IMPLEMENTATION/BITSTREAM/DEVICE PROGRAMMING)"
    puts "REVIEW: utilization, clocks, IO, estimated timing; no final STA or hardware PASS"
}
set ebaz28_synth_script_dir [file dirname [file normalize [info script]]]
if {[info exists ::ebaz28_synth_test_mode] && $::ebaz28_synth_test_mode} {return}
if {$argc != 3} {error "Usage: synth_saved_gpio_bd.tcl copied.xpr copied.bd report_dir"}
ebaz28_synth_saved_bd {*}$argv
