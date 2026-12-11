# REFERENCE ONLY — verify EBAZ4205 PCB revision and PL bank voltage 3.3 V.
# AXI GPIO bit0 = RED LED W14; bit1 = GREEN LED W13; active LOW.
# No autonomous blink logic is present in this design.
set_property PACKAGE_PIN W14 [get_ports {ebaz28_led_o[0]}]
set_property IOSTANDARD LVCMOS33 [get_ports {ebaz28_led_o[0]}]
set_property PACKAGE_PIN W13 [get_ports {ebaz28_led_o[1]}]
set_property IOSTANDARD LVCMOS33 [get_ports {ebaz28_led_o[1]}]
