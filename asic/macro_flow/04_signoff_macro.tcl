# Clean Sign-off Closure Session on Assembled 5-Partition viterbi_top
setMultiCpuUsage -localCpu 8

set init_verilog "./asic/macro_flow/results/viterbi_top_assembled_raw.v"
set init_top_cell "viterbi_top"
set init_lef_file {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set init_mmmc_file "./asic/macro_flow/mmmc_macro.view"
set init_pwr_net "VDD"
set init_gnd_net "VSS"

init_design
setDesignMode -process 130
setAnalysisMode -analysisType onChipVariation

defIn ./asic/macro_flow/results/viterbi_top_assembled_raw.def

# Enable propagated clock latency for accurate sign-off STA
set_propagated_clock [all_clocks]
update_constraint_mode -name cm_func -sdc_files {./asic/macro_flow/syn/viterbi_top_syn_hier.sdc}
set_propagated_clock [all_clocks]


globalNetConnect VDD -type pgpin -pin VDD -inst * -override
globalNetConnect VSS -type pgpin -pin VSS -inst * -override
globalNetConnect VDD -type tiehi -inst *
globalNetConnect VSS -type tielo -inst *

# Stitch PG rails across partition seams cleanly & remove old fillers before ECO
deleteFiller -prefix FILLER
sroute -connect {corePin} -layerChangeRange {met1 met5} \
  -blockPinTarget {nearestTarget} -corePinTarget {stripe} \
  -allowJogging 1 -crossoverViaLayerRange {met1 met5} \
  -nets {VDD VSS} -allowLayerChange 1 -targetViaLayerRange {met1 met5}
editTrim -all

# Clean ECO route + timing check + hold check on REAL full-chip silicon!
setNanoRouteMode -quiet -routeWithTimingDriven true
setNanoRouteMode -quiet -routeWithSiDriven true
ecoRoute -fix_drc

optDesign -postRoute
optDesign -postRoute -hold

addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -prefix FILLER -fitGap
ecoRoute -fix_drc

set rdir ./asic/macro_flow/reports
set odir ./asic/macro_flow/results

verify_drc -report $rdir/macro_drc.rpt
verifyConnectivity -type all -error 1000 -warning 50 -report $rdir/macro_conn.rpt
report_timing -max_paths 10 -late  > $rdir/macro_timing_setup.rpt
report_timing -max_paths 10 -early > $rdir/macro_timing_hold.rpt
report_area > $rdir/macro_area.rpt
report_power -view view_tt > $rdir/macro_power_tt.rpt
report_power -view view_ss > $rdir/macro_power_ss.rpt
summaryReport -noHtml -outfile $rdir/macro_summary.rpt

saveDesign $odir/viterbi_top_macro.enc
saveNetlist $odir/viterbi_top_macro.v
write_sdf -ideal_clock_network $odir/viterbi_top_macro.sdf
streamOut $odir/viterbi_top_macro.gds -libName DesignLib -units 1000 -mode ALL

puts "=== SIGNOFF MACRO COMPLETE ==="
exit
