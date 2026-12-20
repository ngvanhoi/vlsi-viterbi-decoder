setMultiCpuUsage -localCpu 8
restoreDesign ./asic/macro_flow/results/viterbi_top_macro.enc.dat viterbi_top
set_power_analysis_mode -reset
set_power_analysis_mode -method static -corner max -create_binary_db false -write_static_currents false
read_activity_file -format VCD -scope tb_viterbi_gls/dut ./asic/macro_flow/results/gls_macro.vcd
report_power -view view_ss > ./asic/macro_flow/reports/macro_power_vcd_ss.rpt
report_power -view view_tt > ./asic/macro_flow/reports/macro_power_vcd_tt.rpt
report_power -view view_ff > ./asic/macro_flow/reports/macro_power_vcd_ff.rpt
puts "=== VCD POWER MACRO COMPLETE ==="
exit
