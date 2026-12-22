setMultiCpuUsage -localCpu 8
restoreDesign ./asic/macro_flow/results/viterbi_top_macro.enc.dat viterbi_top
globalNetConnect VDD -type pgpin -pin VDD -inst * -override
globalNetConnect VSS -type pgpin -pin VSS -inst * -override
set_power_analysis_mode -reset
set_power_analysis_mode -method static -corner max -create_binary_db false -write_static_currents false
read_activity_file -format VCD -scope tb_viterbi_gls/dut ./asic/macro_flow/results/gls_macro.vcd
report_power -view view_tt > ./asic/macro_flow/reports/macro_power_vcd_tt_clean.rpt
report_power -view view_tt -hierarchy all > ./asic/macro_flow/reports/macro_power_vcd_hier_tt_clean.rpt
puts "=== CLEAN TT VCD POWER COMPLETE ==="
exit
