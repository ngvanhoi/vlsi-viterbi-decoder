# Cadence Innovus 21.1 Place & Route Script for viterbi_top (sky130_scl_9T)
setMultiCpuUsage -localCpu 8

set init_verilog "./asic/results/viterbi_top_syn.v"
set init_top_cell "viterbi_top"
set init_lef_file {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set init_mmmc_file "./asic/mmmc.view"
set init_pwr_net "VDD"
set init_gnd_net "VSS"

init_design
setDesignMode -process 130

# Floorplan: 85% utilization, compact 2.0 um ring margin
floorPlan -site CoreSite -r 1.0 0.85 2.0 2.0 2.0 2.0

# Physical IO pin placement on met3 (LEFT: 19 inputs, RIGHT: 9 outputs)
editPin -pin {clk rstn viterbi_enable input_data[0] input_data[1] input_data[2] input_data[3] input_data[4] input_data[5] input_data[6] input_data[7] input_data[8] input_data[9] input_data[10] input_data[11] input_data[12] input_data[13] input_data[14] input_data[15]} \
  -side LEFT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 4.0 -snap TRACK -fixOverlap 1 -fixedPin 1
editPin -pin {output_done output_data[0] output_data[1] output_data[2] output_data[3] output_data[4] output_data[5] output_data[6] output_data[7]} \
  -side RIGHT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 8.0 -snap TRACK -fixOverlap 1 -fixedPin 1

# Global net connections
globalNetConnect VDD -type pgpin -pin VDD -inst * -override
globalNetConnect VSS -type pgpin -pin VSS -inst * -override
globalNetConnect VDD -type tiehi -inst *
globalNetConnect VSS -type tielo -inst *

# Compact power rings (met4 vertical, met3 horizontal)
# offset 0.55 gives >= 0.55 um clearance from top/bottom VDD follow-pin via2 pads
addRing -nets {VDD VSS} -type core_rings -follow core \
  -layer {top met3 bottom met3 left met4 right met4} \
  -width {top 0.5 bottom 0.5 left 0.5 right 0.5} \
  -spacing {top 0.35 bottom 0.35 left 0.35 right 0.35} \
  -offset {top 0.55 bottom 0.55 left 0.55 right 0.55}

# Vertical met4 power stripes extending cleanly to top/bottom rings
setAddStripeMode -extend_to_closest_target ring
addStripe -nets {VDD VSS} -layer met4 -direction vertical \
  -width 0.5 -spacing 0.35 -set_to_set_distance 35.0 -start_offset 15.0

# Follow-pin rails + trim any dangling stubs
sroute -connect {corePin} -layerChangeRange {met1 met5} \
  -blockPinTarget {nearestTarget} -corePinTarget {stripe} \
  -allowJogging 1 -crossoverViaLayerRange {met1 met5} \
  -nets {VDD VSS} -allowLayerChange 1 -targetViaLayerRange {met1 met5}
editTrim -all

# Placement & Pre-CTS optimization
setPlaceMode -fp false
place_opt_design

# Clock Tree Synthesis (CTS)
set_ccopt_property buffer_cells {CLKBUFX2 CLKBUFX4 CLKBUFX8}
set_ccopt_property inverter_cells {CLKINVX1 CLKINVX2 CLKINVX4 CLKINVX8}
set_ccopt_property target_max_trans 0.30
set_ccopt_property target_skew 0.15
ccopt_design

optDesign -postCTS
optDesign -postCTS -hold

# Routing & Post-Route optimization
setNanoRouteMode -quiet -routeWithTimingDriven true
setNanoRouteMode -quiet -routeWithSiDriven true
routeDesign -globalDetail

setAnalysisMode -analysisType onChipVariation
optDesign -postRoute
optDesign -postRoute -hold

# Add filler cells and fix any post-filler signal-to-rail DRC
addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -prefix FILLER -fitGap
ecoRoute -fix_drc

# Physical & connectivity checks
verify_drc -report ./asic/reports/innovus_drc.rpt
verifyConnectivity -type all -error 1000 -warning 50 -report ./asic/reports/innovus_connectivity.rpt

# Reports (setup/hold, area, power)
report_timing -max_paths 10 -late  > ./asic/reports/innovus_timing_setup.rpt
report_timing -max_paths 10 -early > ./asic/reports/innovus_timing_hold.rpt
report_area   > ./asic/reports/innovus_area.rpt
report_power  -view view_tt > ./asic/reports/innovus_power_tt.rpt
report_power  -view view_ss > ./asic/reports/innovus_power_ss.rpt
summaryReport -noHtml -outfile ./asic/reports/innovus_summary.rpt

# Save DB & deliverables
saveDesign ./asic/results/viterbi_top_pnr.enc
saveNetlist ./asic/results/viterbi_top_pnr.v
write_sdf -ideal_clock_network ./asic/results/viterbi_top_pnr.sdf
streamOut ./asic/results/viterbi_top.gds -libName DesignLib -units 1000 -mode ALL

puts "=== INNOVUS PNR COMPLETE ==="
exit
