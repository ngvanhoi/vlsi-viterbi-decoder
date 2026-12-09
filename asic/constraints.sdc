# Clock: 225.2 MHz (4.44 ns period)
create_clock -name clk -period 4.44 [get_ports clk]
set_clock_uncertainty -setup 0.15 [get_clocks clk]
set_clock_uncertainty -hold  0.05 [get_clocks clk]
set_clock_transition 0.10 [get_clocks clk]

# Asynchronous active-low reset
set_false_path -from [get_ports rstn]

# I/O timing budgets (0.5 ns external delay)
set_input_delay  0.50 -clock clk [remove_from_collection [all_inputs] [get_ports {clk rstn}]]
set_output_delay 0.50 -clock clk [all_outputs]

# Driving cell and output load (20 fF = 0.02 pF)
set_driving_cell -lib_cell BUFX2 [remove_from_collection [all_inputs] [get_ports clk]]
set_load 0.02 [all_outputs]
set_max_transition 0.50 [current_design]
