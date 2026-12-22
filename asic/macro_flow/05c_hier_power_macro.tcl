setMultiCpuUsage -localCpu 8
restoreDesign ./asic/macro_flow/results/viterbi_top_macro.enc.dat viterbi_top

# Read-only VCD power breakdown by hierarchy (matching 05_vcd_power_macro.tcl)
set_power_analysis_mode -reset
set_power_analysis_mode -method static -corner max -create_binary_db false -write_static_currents false
read_activity_file -format VCD -scope tb_viterbi_gls/dut ./asic/macro_flow/results/gls_macro.vcd

report_power -view view_ss -hierarchy all > ./asic/macro_flow/reports/macro_power_vcd_hier_ss.rpt
report_power -view view_tt -hierarchy all > ./asic/macro_flow/reports/macro_power_vcd_hier_tt.rpt

puts "=== HIER POWER MACRO COMPLETE ==="
exit
