# EBAZ-28.2R: requested-clock trial on an isolated copy. No board/FSBL/synth/bitgen.
proc fc_snapshot {ps path} {
    set d [dict create]
    set f [open $path w]
    foreach k [lsort [list_property $ps]] {
        if {[string match CONFIG.* $k]} {
            set v [get_property $k $ps]
            dict set d $k $v
            puts $f [list $k $v]
        }
    }
    close $f
    if {[dict size $d] < 370} {error "STOP: incomplete PS7 snapshot"}
    return $d
}
proc fc_value {d k} {
    if {![dict exists $d $k]} {return __MISSING__}
    return [dict get $d $k]
}
proc fc_diff {a b path} {
    set f [open $path w]
    set n 0
    foreach k [lsort -unique [concat [dict keys $a] [dict keys $b]]] {
        set x [fc_value $a $k]
        set y [fc_value $b $k]
        if {$x ne $y} {
            incr n
            puts $f [list $k $x $y]
            puts [list FACTORY_CLOCK_DELTA $k $x $y]
        }
    }
    close $f
    puts "FACTORY_CLOCK_DELTA_COUNT=$n"
}
proc fc_report {ps d path} {
    set f [open $path w]
    foreach k [lsort [dict keys $d]] {
        if {[regexp {PCW_.*(PLL|CLK|FREQ|DIVISOR|GP0)} $k]} {
            puts $f [list $k [dict get $d $k]]
        }
    }
    foreach i {0 1 2 3} {
        set p [get_bd_pins -quiet $ps/FCLK_CLK$i]
        if {[llength $p] == 1} {
            set hz [get_property -quiet CONFIG.FREQ_HZ $p]
            puts $f [list FCLK$i CONFIG.FREQ_HZ $hz]
            puts [list FACTORY_CLOCK_PIN FCLK$i $hz]
        } else {
            puts $f [list FCLK$i NOT_EXPOSED]
        }
    }
    close $f
}
proc fc_require_num {v label} {
    if {![string is double -strict $v]} {error "STOP: non-numeric $label: $v"}
    return $v
}
proc fc_check_clock {ps d i low nominal divisor} {
    set p [get_bd_pins -quiet $ps/FCLK_CLK$i]
    if {[llength $p] != 1} {error "STOP: FCLK$i absent"}
    set hz [fc_require_num [get_property -quiet CONFIG.FREQ_HZ $p] FCLK$i]
    if {$hz < $low || abs($hz-$nominal)>1000} {error "STOP: FCLK$i metadata $hz does not match target $nominal"}
    set src [fc_value $d [format CONFIG.PCW_FCLK%d_PERIPHERAL_CLKSRC $i]]
    set d0 [fc_require_num [fc_value $d [format CONFIG.PCW_FCLK%d_PERIPHERAL_DIVISOR0 $i]] D0]
    set d1 [fc_require_num [fc_value $d [format CONFIG.PCW_FCLK%d_PERIPHERAL_DIVISOR1 $i]] D1]
    if {$src ne "IO PLL" || $d0*$d1 != $divisor} {
        error "STOP: FCLK$i model source/divisors differ: $src $d0 $d1"
    }
    puts [list FACTORY_CLOCK_TARGET_MATCH FCLK$i $hz $src $d0 $d1]
}
if {$argc != 3} {error "Usage: copied.xpr copied.bd report_dir"}
lassign $argv xpr bd out
set xpr [file normalize $xpr]
set bd [file normalize $bd]
set out [file normalize $out]
set work [file dirname $out]
set project [file dirname $xpr]
if {![string equal -nocase [file dirname $project] $work] || ![string match FC_* [file tail $work]]} {
    error "STOP: expected an isolated FC_ work directory"
}
if {![file isfile $xpr] || ![file isfile $bd] || ![file isdirectory $out]} {error "STOP: missing copy"}
if {[string first [string tolower "$project/"] [string tolower $bd]] != 0} {error "STOP: BD outside project copy"}
set here [file dirname [file normalize [info script]]]
open_project $xpr
if {![string equal -nocase [file normalize [get_property DIRECTORY [current_project]]] $project]} {error "STOP: Vivado project outside copy"}
if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {error "STOP: wrong part"}
if {[llength [get_files -quiet $bd]] != 1} {error "STOP: copied BD not a project source"}
open_bd_design $bd
set ps processing_system7_0
set cell [get_bd_cells -quiet $ps]
if {[llength $cell] != 1 || ![string match "*processing_system7:5.5" [get_property VLNV $cell]]} {error "STOP: wrong PS7 cell"}
set before [fc_snapshot $cell [file join $out factory_clock_before.tcllist]]
fc_report $ps $before [file join $out factory_clocks_before.tcllist]
foreach {k expected} {
    CONFIG.PCW_USE_M_AXI_GP0 1
    CONFIG.PCW_IOPLL_CTRL_FBDIV 42
    CONFIG.PCW_FPGA_FCLK0_ENABLE 1
    CONFIG.PCW_FPGA_FCLK3_ENABLE 1
    CONFIG.PCW_ENET0_ENET0_IO EMIO
} {
    if {[fc_value $before $k] ne $expected} {error "STOP: original reference invariant $k"}
}
# Vivado may serialize Hz as decimal or scientific notation on reopening a BD.
source [file join $here gpio_clock_guard.tcl]
foreach {i expected} {0 50000000 3 25000000} {
    set raw [get_property CONFIG.FREQ_HZ [get_bd_pins $ps/FCLK_CLK$i]]
    if {[catch {ebaz28_normalize_clock_hz $raw} actual] || $actual != $expected} {
        error "STOP: source clock FCLK$i mismatch: actual=$raw expected=$expected Hz"
    }
    puts [list FACTORY_CLOCK_BASELINE_MATCH FCLK$i $raw $actual]
}
set req [list CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ 125 CONFIG.PCW_FPGA3_PERIPHERAL_FREQMHZ 41.666667]
foreach {k v} $req {
    if {![dict exists $before $k]} {error "STOP: missing requested property $k"}
}
puts [list FACTORY_CLOCK_REQUEST {*}$req]
# Only requested frequencies are written, never guessed manual-mode or derived settings.
set rc [catch {set_property -dict $req $cell} msg]
set after_set [fc_snapshot $cell [file join $out factory_clock_after_set.tcllist]]
fc_diff $before $after_set [file join $out factory_clock_delta_after_set.tcllist]
fc_report $ps $after_set [file join $out factory_clocks_after_set.tcllist]
if {$rc} {error "STOP: clock request failed: $msg"}
set rc [catch {validate_bd_design} msg]
set after [fc_snapshot $cell [file join $out factory_clock_after_validate.tcllist]]
fc_diff $before $after [file join $out factory_clock_delta.tcllist]
fc_report $ps $after [file join $out factory_clocks_after_validate.tcllist]
if {$rc} {error "STOP: BD validation failed: $msg"}
if {[fc_value $after CONFIG.PCW_USE_M_AXI_GP0] ne "1" ||
    [fc_value $after CONFIG.PCW_ENET0_ENET0_IO] ne "EMIO"} {error "STOP: GP0/EMIO changed"}
source [file join $here add_axi_gpio_to_ps7.tcl]
ebaz28_verify_gpio_reset_and_clock $ps ebaz28_axi_gpio ebaz28_axi_interconnect ebaz28_axi_reset ebaz28_locked ebaz28_debug_inactive
set fdiv [fc_require_num [fc_value $after CONFIG.PCW_IOPLL_CTRL_FBDIV] IO_PLL_FDIV]
set mhz [fc_require_num [fc_value $after CONFIG.PCW_IO_IO_PLL_FREQMHZ] IO_PLL_MHZ]
if {$fdiv != 30 || abs($mhz-1000)>0.001} {
    error "STOP: model IO PLL differs from observed runtime: FDIV=$fdiv MHz=$mhz; review solver deltas"
}
fc_check_clock $ps $after 0 124999875 125000000 8
fc_check_clock $ps $after 3 41666625 41666666.6667 24
# Save the isolated copy for review only. Full config delta review still mandatory.
save_bd_design
close_project
puts "EBAZ28_FACTORY_CLOCK_TRIAL_REVIEW_READY (MODEL MATCH; FULL DELTA REVIEW REQUIRED)"
puts "HARDWARE APPROVAL: NO; SYNTHESIS APPROVAL: NO; NO TARGET ACCESS"
