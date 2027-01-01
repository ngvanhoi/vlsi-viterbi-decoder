set p [file normalize ../pdk/sky130_scl_9T_2025_10]
set w $env(WORKLOAD)
setMultiCpuUsage -localCpu 4
set init_verilog ./syn/viterbi_top_syn_hier.v
set init_top_cell viterbi_top
set init_lef_file [list $p/lef/sky130_scl_9T.tlef $p/lef/sky130_scl_9T.lef $p/lef/sky130_scl_9T_phyCells.lef]
set init_mmmc_file ../common/config/pre_mmmc.view
set init_pwr_net VDD
set init_gnd_net VSS
init_design
setDesignMode -process 130
foreach n {VDD VSS} {globalNetConnect $n -type pgpin -pin $n -inst * -override}
set_power_analysis_mode -reset
set_power_analysis_mode -method static -corner max -create_binary_db false -write_static_currents false
read_activity_file -format VCD -scope tb_viterbi_gls/dut ./gls/$w.vcd
foreach c {ss tt ff} {
    report_power -view view_$c > ./power_mmmc/${w}_${c}.rpt
    report_power -view view_$c -hierarchy all > ./power_mmmc/${w}_hier_${c}.rpt
}
puts "POWER9_DONE"
exit
