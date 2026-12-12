# EBAZ-28.2: inspect/import the pinned KeitetsuWorks PS7 REFERENCE, not a trusted board preset.
# Only data from the CONFIG.PCW_* list is parsed; the third-party Tcl is never sourced.
# No validation of the physical board, synthesis, implementation or programming.
proc ebaz28_read_reference {path} {
    set fd [open $path r]
    fconfigure $fd -encoding utf-8 -translation auto
    set text [read $fd]
    close $fd
    set anchor [string first {# Create instance: processing_system7_0, and set properties} $text]
    if {$anchor < 0} {error "STOP: missing PS7 instance marker"}
    set marker {set_property -dict [ list}
    set start [string first $marker $text $anchor]
    if {$start < 0} {error "STOP: missing PS7 property list"}
    incr start [string length $marker]
    set end [string first {] $processing_system7_0} $text $start]
    if {$end < 0} {error "STOP: missing PS7 property list terminator"}
    set data [string range $text $start [expr {$end - 1}]]
    regsub -all {\\\r?\n[ \t]*} $data { } data
    if {[llength $data] != 740} {error "STOP: expected exactly 370 key/value pairs"}
    set props [dict create]
    foreach {key val} $data {
        if {![regexp {^CONFIG\.PCW_[A-Z0-9_]+$} $key] || [dict exists $props $key]} {
            error "STOP: unexpected/duplicate PS7 key $key"
        }
        dict set props $key $val
    }
    foreach {key expected} {
        CONFIG.PCW_DDR_RAM_HIGHADDR 0x0FFFFFFF
        CONFIG.PCW_UIPARAM_DDR_BUS_WIDTH {16 Bit}
        CONFIG.PCW_UIPARAM_DDR_DEVICE_CAPACITY {2048 MBits}
        CONFIG.PCW_UART1_UART1_IO {MIO 24 .. 25}
        CONFIG.PCW_SD0_SD0_IO {MIO 40 .. 45}
        CONFIG.PCW_NAND_PERIPHERAL_ENABLE 1
        CONFIG.PCW_ENET0_ENET0_IO EMIO
        CONFIG.PCW_FPGA_FCLK0_ENABLE 1
        CONFIG.PCW_USE_M_AXI_GP0 0
    } {
        if {![dict exists $props $key] || [dict get $props $key] ne $expected} {
            error "STOP: reference invariant differs: $key"
        }
    }
    return $props
}

if {$argc != 2 && $argc != 3} {error "Usage: reference.tcl output_dir ?parse_only?"}
set input [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {![file isdirectory $out]} {error "STOP: output directory missing"}
if {$argc == 3 && [lindex $argv 2] ne "parse_only"} {error "STOP: unsupported mode"}
set expected [ebaz28_read_reference $input]
set report [file join $out ps7_reference_requested.tcllist]
set fd [open $report w]
foreach key [lsort [dict keys $expected]] {puts $fd [list $key [dict get $expected $key]]}
close $fd
puts "EBAZ28_PS7_REFERENCE_PARSE_PASS [dict size $expected] properties (REFERENCE ONLY)"
if {$argc == 3} {exit 0}

# Fresh, disposable offline project. Preserve the reference GP0=0.
set project_dir [file join $out ps7_reference]
if {[file exists $project_dir]} {error "STOP: project directory already exists"}
if {[llength [get_parts -quiet xc7z010clg400-1]] != 1} {error "STOP: XC7Z010CLG400-1 not installed"}
create_project ps7_reference $project_dir -part xc7z010clg400-1
create_bd_design ps7_reference_bd
if {[llength [get_ipdefs -all -quiet xilinx.com:ip:processing_system7:5.5]] != 1} {
    error "STOP: required processing_system7:5.5 missing or ambiguous"
}
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7:5.5 processing_system7_0]
set_property -dict $expected $ps
set fd [open [file join $out ps7_reference_actual.tcllist] w]
foreach key [lsort [list_property $ps]] {
    if {[string match CONFIG.* $key]} {puts $fd [list $key [get_property $key $ps]]}
}
close $fd
set fd [open [file join $out ps7_reference_differences.tcllist] w]
set diff 0
set actual_keys [list_property $ps]
foreach key [lsort [dict keys $expected]] {
    set want [dict get $expected $key]
    if {[lsearch -exact $actual_keys $key] < 0} {
        set got {PROPERTY_NOT_FOUND}
    } else {
        set got [get_property $key $ps]
    }
    if {$got ne $want} {puts $fd [list $key $want $got]; incr diff}
}
close $fd
# Expose the PS DDR and fixed IO; other ports are deliberately not connected.
foreach name {DDR FIXED_IO} {
    set pin [get_bd_intf_pins -quiet processing_system7_0/$name]
    if {[llength $pin] != 1} {error "STOP: missing PS7 interface $name"}
    make_bd_intf_pins_external $pin
}
save_bd_design
puts "REFERENCE_STRING_DIFFERENCES=$diff (review report; not a compatibility verdict)"
puts "EBAZ28_PS7_REFERENCE_IMPORTED_OFFLINE_ONLY"
puts "PENDING: Vivado property review, physical DDR/MIO/clock equivalence, GP0 and AXI GPIO integration."
close_project
