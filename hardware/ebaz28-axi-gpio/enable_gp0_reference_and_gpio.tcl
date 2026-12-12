# EBAZ-28.2: OFFLINE ONLY, on a separate copy of the imported PS7 REFERENCE.
# This is not a verified physical-board PS7 baseline.
# Enable GP0 as an explicit isolated change; reuse the November bd_only flow.
# Arguments: copied.xpr copied.bd report_dir original_requested.tcllist
# Preserve Tcl string representations: expr ternaries canonicalize numeric values.
proc ref_value {values key} {
    if {[dict exists $values $key]} {return [dict get $values $key]}
    return "__MISSING__"
}
# Exact decimal canonicalization, without floating-point rounding or tolerance.
proc ref_decimal {value} {
    if {![regexp {^([0-9]+)\.([0-9]+)$} $value -> whole fraction]} {return "INVALID"}
    set whole [string trimleft $whole 0]
    if {$whole eq ""} {set whole 0}
    set fraction [string trimright $fraction 0]
    return "$whole.$fraction"
}
proc ref_equivalence {key expected actual} {
    if {$expected eq $actual} {return exact}
    if {$key in {CONFIG.PCW_MIO_TREE_PERIPHERALS CONFIG.PCW_MIO_TREE_SIGNALS} &&
        [string index $expected 0] eq " " &&
        [string range $expected 1 end] eq $actual &&
        [llength [split $actual #]] == 54} {return mio_leading_space}
    if {[regexp {^CONFIG\.PCW_ACT_(CAN|DCI|ENET0|ENET1|FPGA0|FPGA1|FPGA2|FPGA3|PCAP|QSPI|SDIO|SMC|SPI|TPIU|UART)_PERIPHERAL_FREQMHZ$} $key] ||
        $key eq "CONFIG.PCW_IO_IO_PLL_FREQMHZ"} {
        set a [ref_decimal $expected]
        set b [ref_decimal $actual]
        if {$a ne "INVALID" && $a eq $b} {return decimal_format}
    }
    if {$key eq "CONFIG.PCW_DDR_RAM_HIGHADDR" &&
        $expected eq "0x0FFFFFFF" && $actual eq "268435455"} {return address_format}
    return different
}

proc ref_snapshot {cell} {
    set result [dict create]
    foreach key [lsort [list_property $cell]] {
        if {[string match CONFIG.* $key]} {
            dict set result $key [get_property $key $cell]
        }
    }
    return $result
}
proc ref_write {path values} {
    set f [open $path w]
    foreach key [lsort [dict keys $values]] {
        puts $f [list $key [dict get $values $key]]
    }
    close $f
}
proc ref_diff {path before after} {
    set f [open $path w]
    set changes {}
    foreach key [lsort -unique [concat [dict keys $before] [dict keys $after]]] {
        set a [ref_value $before $key]
        set b [ref_value $after $key]
        if {$a ne $b} {
            lappend changes $key
            puts $f [list $key $a $b]
        }
    }
    close $f
    return $changes
}
if {$argc != 4} {error "Usage: copied.xpr copied.bd report_dir original_requested.tcllist"}
lassign $argv project_path bd_path report_dir requested_path
set project_path [file normalize $project_path]
set bd_path [file normalize $bd_path]
set report_dir [file normalize $report_dir]
set requested_path [file normalize $requested_path]
foreach p [list $project_path $bd_path $requested_path] {
    if {![file isfile $p]} {error "STOP: missing input $p"}
}
if {![file isdirectory $report_dir]} {error "STOP: report directory missing"}
set here [file dirname [file normalize [info script]]]
set f [open $requested_path r]
fconfigure $f -encoding utf-8 -translation auto
set requested_data [read $f]
close $f
set requested [dict create {*}$requested_data]
if {[dict size $requested] != 370} {error "STOP: expected 370 reference properties"}

open_project $project_path
if {[string tolower [get_property PART [current_project]]] ne "xc7z010clg400-1"} {
    error "STOP: wrong FPGA part"
}
open_bd_design $bd_path
set ps [get_bd_cells -quiet processing_system7_0]
if {[llength $ps] != 1 || ![string match "*processing_system7:5.5" [get_property VLNV $ps]]} {
    error "STOP: reference PS7 5.5 cell not found"
}
set before [ref_snapshot $ps]
ref_write [file join $report_dir reference_before_gp0.tcllist] $before

# Record recognized formatting-only differences separately.
# Any unrecognized property mismatch is a STOP. GP0 delta below remains strict.
set n 0
set mismatches {}
set f [open [file join $report_dir reference_reopen_differences.tcllist] w]
set nf [open [file join $report_dir reference_reopen_normalizations.tcllist] w]
dict for {key expected} $requested {
    set actual [ref_value $before $key]
    set reason [ref_equivalence $key $expected $actual]
    if {$reason eq "exact"} {continue}
    if {$reason ne "different"} {
        incr n
        puts $nf [list $key $expected $actual $reason]
        continue
    }
    lappend mismatches $key
    puts $f [list $key $expected $actual]
}
close $f
close $nf
if {[llength $mismatches]} {
    error "STOP: reopened reference differs; inspect reference_reopen_differences.tcllist"
}
puts "EBAZ28_REFERENCE_REOPEN_MATCH_PASS normalized=$n (REFERENCE ONLY)"
set gpkey CONFIG.PCW_USE_M_AXI_GP0
if {[dict get $before $gpkey] ne "0"} {error "STOP: require untouched GP0=0 reference copy"}
set_property $gpkey 1 $ps
set after [ref_snapshot $ps]
ref_write [file join $report_dir reference_after_gp0.tcllist] $after
set changes [ref_diff [file join $report_dir reference_gp0_changes.tcllist] $before $after]
puts "GP0_CHANGED_PROPERTIES=$changes"
if {$changes ne [list $gpkey] || [dict get $after $gpkey] ne "1"} {
    error "STOP: additional CONFIG changes; review reference_gp0_changes.tcllist before proceeding"
}
if {[llength [get_bd_intf_pins -quiet processing_system7_0/M_AXI_GP0]] != 1} {
    error "STOP: GP0 interface not exposed"
}
foreach name {FCLK_CLK0 FCLK_RESET0_N M_AXI_GP0_ACLK} {
    if {[llength [get_bd_pins -quiet processing_system7_0/$name]] != 1} {
        error "STOP: missing required PS7 pin $name"
    }
}
save_bd_design
close_project
puts "EBAZ28_GP0_ONLY_CHANGE_PASS (REFERENCE ONLY)"
# Reuse existing gate, force bd_only regardless of incoming environment.
# Physical-board compatibility remains PENDING; no synth/route/bitstream/hardware.
set ::env(EBAZ28_PROJECT_XPR) $project_path
set ::env(EBAZ28_BD_FILE) $bd_path
set ::env(EBAZ28_REPORT_DIR) $report_dir
set ::env(EBAZ28_PS_CELL) processing_system7_0
set ::env(EBAZ28_BUILD_MODE) bd_only
set ebaz28_reference_gp0_clock_delta 1
source [file join $here build_existing_ps7.tcl]
