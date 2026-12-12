# Test only the run-result decision; no Vivado commands executed.
set ebaz28_synth_test_mode 1
source [file join [file dirname [info script]] synth_saved_gpio_bd.tcl]
set n 0
foreach {progress status want} {100% {synth_design Complete!} 0 100% {synth_design ERROR} 1 50% {synth_design Complete!} 1 100% {synth_design Complete! Failed} 1 100% {Not started} 1 100% {synth_design Cancelled} 1} {
    set rc [catch {ebaz28_check_synth_result $progress $status} msg]
    if {$rc != $want} {error "FAIL: $progress $status => $rc $msg"}
    incr n
    puts [list PASS $progress $status]
}
puts "EBAZ28_SYNTH_RESULT_GUARD_TEST_PASS ($n tests; no Vivado)"
