# ####################################################################

#  Created by Genus(TM) Synthesis Solution 21.19-s055_1 on Mon Dec 07 16:13:49 +07 2026

# ####################################################################

set sdc_version 2.0

set_units -capacitance 1000fF
set_units -time 1000ps

# Set the current design
current_design viterbi_top

create_clock -name "clk" -period 4.44 -waveform {0.0 2.22} [get_ports clk]
set_clock_transition 0.1 [get_clocks clk]
set_load -pin_load 0.02 [get_ports {output_data[7]}]
set_load -pin_load 0.02 [get_ports {output_data[6]}]
set_load -pin_load 0.02 [get_ports {output_data[5]}]
set_load -pin_load 0.02 [get_ports {output_data[4]}]
set_load -pin_load 0.02 [get_ports {output_data[3]}]
set_load -pin_load 0.02 [get_ports {output_data[2]}]
set_load -pin_load 0.02 [get_ports {output_data[1]}]
set_load -pin_load 0.02 [get_ports {output_data[0]}]
set_load -pin_load 0.02 [get_ports output_done]
set_false_path -from [get_ports rstn]
set_clock_gating_check -setup 0.0 
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports viterbi_enable]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[15]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[14]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[13]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[12]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[11]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[10]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[9]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[8]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[7]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[6]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[5]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[4]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[3]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[2]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[1]}]
set_input_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {input_data[0]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[7]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[6]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[5]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[4]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[3]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[2]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[1]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports {output_data[0]}]
set_output_delay -clock [get_clocks clk] -add_delay 0.5 [get_ports output_done]
set_max_transition 0.5 [current_design]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports rstn]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports viterbi_enable]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[15]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[14]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[13]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[12]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[11]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[10]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[9]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[8]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[7]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[6]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[5]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[4]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[3]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[2]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[1]}]
set_driving_cell -lib_cell BUFX2 -library sky130_ss_1.62_125 -pin "Y" [get_ports {input_data[0]}]
set_clock_uncertainty -setup 0.15 [get_clocks clk]
set_clock_uncertainty -hold 0.05 [get_clocks clk]
