# Cadence Genus 21.1 Synthesis Script for viterbi_top (sky130_scl_9T)
set_db init_lib_search_path /PDK/sky130_scl_9T_0.0.3/lib
set_db init_hdl_search_path ./rtl
set_db library sky130_ss_1.62_125_nldm.lib
set_db lef_library {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set_db information_level 6
set_db max_cpus_per_server 8

# Read Verilog-2001 RTL
read_hdl -v2001 {bmu.v acsu.v smu_re.v min_selector.v fsm_controller.v viterbi_top.v}
elaborate viterbi_top
check_design -unresolved

# Read SDC constraints
read_sdc ./asic/constraints.sdc

# Synthesis
set_db syn_generic_effort high
set_db syn_map_effort high
set_db syn_opt_effort high

syn_generic
syn_map
syn_opt

# Create output directories
file mkdir ./asic/reports
file mkdir ./asic/results

# Reports
report_qor    > ./asic/reports/genus_qor.rpt
report_timing > ./asic/reports/genus_timing.rpt
report_area   > ./asic/reports/genus_area.rpt
report_power  > ./asic/reports/genus_power.rpt
report_gates  > ./asic/reports/genus_gates.rpt

# Outputs for Innovus
write_hdl > ./asic/results/viterbi_top_syn.v
write_sdc > ./asic/results/viterbi_top_syn.sdc

puts "=== GENUS SYNTHESIS COMPLETE ==="
exit
