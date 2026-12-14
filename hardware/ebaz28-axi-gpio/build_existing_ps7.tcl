# EBAZ-28.2: OFFLINE Vivado build to routed checkpoint, no bitstream.
# Works ONLY with a separate TEST .xpr/.bd containing independently
# validated Zynq PS7 DDR/MIO/UART setup. Does not synthesize a PS7 preset.
# Does NOT run on target board; never programs NAND, PL, bootloader or Linux.
#
# Required environment (set in Windows PowerShell on Vivado host):
# EBAZ28_PROJECT_XPR = absolute path to TEST COPY of project .xpr
# EBAZ28_BD_FILE = absolute path to the .bd in that test project
# EBAZ28_REPORT_DIR = private, existing writable report directory
# Optional EBAZ28_PS_CELL=processing_system7_0
# Optional EBAZ28_BUILD_MODE=bd_only|route (default bd_only)
#
# bd_only: integrate AXI GPIO, validate block design and generate HDL wrapper.
# route: additionally synthesize, place/route and emit DRC/timing reports.
#          No write_bitstream command is ever used.

proc ebaz28_require_env {name} {
    if {![info exists ::env($name)] || [string trim $::env($name)] eq ""} {
        error "STOP: set required environment variable $name"
    }
    return $::env($name)
}

proc ebaz28_ps7_snapshot {cell} {
    set result {}
    foreach property [lsort [list_property $cell]] {
        if {[string match "CONFIG.*" $property]} {
            lappend result [list $property [get_property $property $cell]]
        }
    }
    if {[llength $result] < 20} {
        error "STOP: PS7 config snapshot unexpectedly small; verify real PS7 IP"
    }
    return $result
}

proc ebaz28_write_snapshot {path snapshot} {
    set handle [open $path w]
    foreach entry $snapshot {
        puts $handle [list {*}$entry]
    }
    close $handle
}

proc ebaz28_report_and_gate {report_dir} {
    # The Vivado reports are private and must be reviewed before bitstream.
    set drc_file [file join $report_dir "ebaz28_drc.rpt"]
    set timing_file [file join $report_dir "ebaz28_timing_summary.rpt"]
    report_drc -file $drc_file
    report_timing_summary -file $timing_file
    report_route_status -file [file join $report_dir "ebaz28_route_status.rpt"]
    report_utilization -hierarchical -file [file join $report_dir "ebaz28_utilization.rpt"]
    check_timing -verbose -file [file join $report_dir "ebaz28_check_timing.rpt"]
    set blocking_violations {}
    foreach v [get_drc_violations -quiet] {
        set severity [string tolower [get_property SEVERITY $v]]
        if {$severity eq "error" || $severity eq "critical warning"} {
            lappend blocking_violations [list $v $severity]
        }
    }
    if {[llength $blocking_violations] > 0} {
        error "STOP: [llength $blocking_violations] DRC errors/critical warnings, see $drc_file"
    }
    set paths [get_timing_paths -setup -max_paths 1 -quiet]
    if {[llength $paths] == 0} {
        error "STOP: no constrained setup timing paths found; check_timing and constraints required"
    }
    set slack [get_property SLACK [lindex $paths 0]]
    if {![string is double -strict $slack] || $slack < 0.0} {
        error "STOP: worst setup path slack is negative/unknown: $slack"
    }
    puts "EBAZ28_ROUTE_REPORT_GATE_PASS (PRELIMINARY; MANUAL REVIEW REQUIRED)"
}

# START: offline use, no commands to download/program/write bitstream.
set project_path [file normalize [ebaz28_require_env EBAZ28_PROJECT_XPR]]
set bd_path [file normalize [ebaz28_require_env EBAZ28_BD_FILE]]
set report_dir [file normalize [ebaz28_require_env EBAZ28_REPORT_DIR]]
set ps_name "processing_system7_0"
if {[info exists ::env(EBAZ28_PS_CELL)] && [string trim $::env(EBAZ28_PS_CELL)] ne ""} {
    set ps_name $::env(EBAZ28_PS_CELL)
}
set build_mode "bd_only"
if {[info exists ::env(EBAZ28_BUILD_MODE)]} {
    set build_mode $::env(EBAZ28_BUILD_MODE)
}
if {$build_mode ne "bd_only" && $build_mode ne "route"} {
    error "STOP: EBAZ28_BUILD_MODE must be bd_only or route"
}
if {![file isfile $project_path] || [file extension $project_path] ne ".xpr"} {
    error "STOP: valid separate Vivado .xpr project is required"
}
if {![file isfile $bd_path] || [file extension $bd_path] ne ".bd"} {
    error "STOP: valid .bd block design file is required"
}
if {![file isdirectory $report_dir]} {
    error "STOP: EBAZ28_REPORT_DIR must already exist (outside public repository)"
}

open_project $project_path
set part [string tolower [get_property PART [current_project]]]
if {$part ne "xc7z010clg400-1"} {
    error "STOP: unexpected part $part, require xc7z010clg400-1"
}
open_bd_design $bd_path
set ps_cell [get_bd_cells -quiet $ps_name]
if {[llength $ps_cell] != 1} {
    error "STOP: PS7 cell $ps_name must already exist in validated block design"
}
set vlnv [string tolower [get_property VLNV $ps_cell]]
if {![string match "*processing_system7*" $vlnv]} {
    error "STOP: cell $ps_name is not processing_system7 ($vlnv)"
}
set original_ps_config [ebaz28_ps7_snapshot $ps_cell]
ebaz28_write_snapshot [file join $report_dir "ps7_before.tcllist"] $original_ps_config

set here [file dirname [file normalize [info script]]]
source [file join $here "add_axi_gpio_to_ps7.tcl"]
source [file join $here "ps7_gpio_guard.tcl"]
# Only the imported reference wrapper opts into the observed GP0 delta.
if {![info exists ebaz28_reference_gp0_clock_delta]} {set ebaz28_reference_gp0_clock_delta 0}
puts "EBAZ28_APPLYING_GPIO_TO_TEST_PROJECT_ONLY"
ebaz28_add_axi_gpio_leds $ps_name

set after_ps_config [ebaz28_ps7_snapshot [get_bd_cells $ps_name]]
ebaz28_write_snapshot [file join $report_dir "ps7_after.tcllist"] $after_ps_config
if {$ebaz28_reference_gp0_clock_delta && [ebaz28_normalize_clock_hz [get_property CONFIG.FREQ_HZ [get_bd_pins $ps_name/FCLK_CLK0]]] != 50000000} {
    error "STOP: reference FCLK0 metadata must be 50 MHz"
}
set delta [ebaz28_ps7_gpio_delta $original_ps_config $after_ps_config $ebaz28_reference_gp0_clock_delta]
set delta_file [open [file join $report_dir ps7_gpio_accepted_delta.tcllist] w]
foreach entry $delta {puts $delta_file [list {*}$entry]}
close $delta_file
if {[llength $delta]} {
    puts "EBAZ28_PS7_GP0_CLOCK_DELTA_PASS $delta (REFERENCE ONLY)"
} else {
    puts "EBAZ28_PS7_CONFIG_UNCHANGED_PASS (WITHIN THIS PROJECT ONLY)"
}
puts "EBAZ28_PS7_GPIO_DELTA_GATE_PASS (NO OTHER CONFIG CHANGES)"

# Emitted paths and scripts belong to the PRIVATE Vivado test project.
set bd_obj [get_files -quiet $bd_path]
if {[llength $bd_obj] != 1} {
    error "STOP: block design not a project source; add it to the separate test project"
}
generate_target all $bd_obj
set wrappers [make_wrapper -files $bd_obj -top]
if {[llength $wrappers] != 1 || ![file exists [lindex $wrappers 0]]} {
    error "STOP: Vivado did not generate exactly one top HDL wrapper"
}
set wrapper [lindex $wrappers 0]
add_files -norecurse $wrapper
set_property top [file rootname [file tail $wrapper]] [get_filesets sources_1]

set xdc [file join $here "ebaz28_leds_reference.xdc"]
if {![file isfile $xdc]} {
    error "STOP: no LED XDC"
}
add_files -fileset constrs_1 -norecurse $xdc
update_compile_order -fileset sources_1
save_bd_design
puts "EBAZ28_BD_WRAPPER_CREATED_OFFLINE_ONLY (PS7 delta gate passed)"
puts "READ: ps7_before.tcllist and ps7_after.tcllist in $report_dir"
puts "STILL REQUIRED: independently verify inherited PS7/DDR/MIO configuration against real board"

if {$build_mode eq "bd_only"} {
    puts "EBAZ28_BD_ONLY_COMPLETE (NO SYNTHESIS/ROUTE/BITSTREAM/DEVICE PROGRAMMING)"
    close_project
    exit 0
}

launch_runs synth_1 -jobs 4
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {
    error "STOP: synthesis incomplete"
}
launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
    error "STOP: routed implementation incomplete"
}
open_run impl_1
ebaz28_report_and_gate $report_dir
write_checkpoint -force [file join $report_dir "ebaz28_routed_private.dcp"]
puts "EBAZ28_ROUTE_COMPLETE_REPORTS_READY (NOT A BITSTREAM; NOT HARDWARE PASS)"
puts "STOP: manually verify I/O banks, unconstrained paths, PS7/DDR identity, recovery and fan cooling."
close_project
