# Cadence Innovus 21.19 Top-Down Hierarchical Partitioning Flow (Narrow Channel)
setMultiCpuUsage -localCpu 8

set init_verilog "./asic/macro_flow/syn/viterbi_top_syn_hier.v"
set init_top_cell "viterbi_top"
set init_lef_file {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set init_mmmc_file "./asic/macro_flow/mmmc_macro.view"
set init_pwr_net "VDD"
set init_gnd_net "VSS"

init_design
setDesignMode -process 130

# Exact CoreSite-snapped die: Core = 84.64 x 74.52 (184 sites x 18 rows), Die = 88.64 x 78.52 = 6960.0 um^2 (< 7000)
floorPlan -site CoreSite -d 88.64 78.52 2.0 2.0 2.0 2.0

# Top-level IO pins (19 LEFT inputs, 9 RIGHT outputs on met3)
editPin -pin {clk rstn viterbi_enable input_data[0] input_data[1] input_data[2] input_data[3] input_data[4] input_data[5] input_data[6] input_data[7] input_data[8] input_data[9] input_data[10] input_data[11] input_data[12] input_data[13] input_data[14] input_data[15]} \
  -side LEFT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 3.2 -snap TRACK -fixOverlap 1 -fixedPin 1
editPin -pin {output_done output_data[0] output_data[1] output_data[2] output_data[3] output_data[4] output_data[5] output_data[6] output_data[7]} \
  -side RIGHT -layer met3 -pinWidth 0.30 -pinDepth 0.90 \
  -spreadType CENTER -unit MICRON -spacing 6.0 -snap TRACK -fixOverlap 1 -fixedPin 1

# Global PG nets & Power Grid (shared across all 5 ringless partitions)
globalNetConnect VDD -type pgpin -pin VDD -inst * -override
globalNetConnect VSS -type pgpin -pin VSS -inst * -override
globalNetConnect VDD -type tiehi -inst *
globalNetConnect VSS -type tielo -inst *

addRing -nets {VDD VSS} -type core_rings -follow core \
  -layer {top met3 bottom met3 left met4 right met4} \
  -width {top 0.5 bottom 0.5 left 0.5 right 0.5} \
  -spacing {top 0.35 bottom 0.35 left 0.35 right 0.35} \
  -offset {top 0.55 bottom 0.55 left 0.55 right 0.55}

setAddStripeMode -extend_to_closest_target ring
addStripe -nets {VDD VSS} -layer met4 -direction vertical \
  -width 0.5 -spacing 0.35 -set_to_set_distance 35.0 -start_offset 15.0

sroute -connect {corePin} -layerChangeRange {met1 met5} \
  -blockPinTarget {nearestTarget} -corePinTarget {stripe} \
  -allowJogging 1 -crossoverViaLayerRange {met1 met5} \
  -nets {VDD VSS} -allowLayerChange 1 -targetViaLayerRange {met1 met5}
editTrim -all

# Create 5 CoreSite-snapped fences with Narrow Channels (0.92 um = 2 sites)
createFence u_fsm     {2.00  10.28 24.54 76.52}
createFence u_bmu     {2.00   2.00 13.04 10.28}
createFence u_acsu    {25.46  2.00 74.22 39.26}
createFence u_smu     {25.46 39.26 74.22 76.52}
createFence u_min_sel {75.14 18.56 86.64 76.52}

# Define all 5 hierarchical partitions (ringless, shared PG grid)
foreach inst {u_fsm u_bmu u_acsu u_smu u_min_sel} {
    definePartition -hinst $inst -coreSpacing {0.0 0.0 0.0 0.0} \
        -pinLayerTop {2 4} -pinLayerBottom {2 4} -pinLayerLeft {3} -pinLayerRight {3}
}

# Save pre-partitioning floorplan database (required reference for assembleDesign)
saveDesign -def ./asic/macro_flow/top_floorplan.enc

# Prototype placement & global route for pin assignment & timing budgeting
setPlaceMode -fp true
place_design
earlyGlobalRoute

# Assign & check partition boundary pins
assignPtnPin
checkPinAssignment > ./asic/macro_flow/reports/check_pin_assignment.rpt

# Save partition pins & route to connect to pins
savePtnPin -all ./asic/macro_flow/ptn_pins.io
earlyGlobalRoute

# Derive per-partition timing budgets (Cadence official path-based budgeting)
deriveTimingBudget -ptn {fsm_controller bmu acsu smu_re min_selector} -verbose > ./asic/macro_flow/reports/timing_budget.rpt

# Save full-chip pre-commit database for assembleDesign
saveDesign -def ./asic/macro_flow/top_pre_ptn.enc

# Commit partitions & save independent per-block directories
partition
savePartition -dir ./asic/macro_flow/PTN

puts "=== STEP 2 PARTITIONING COMPLETE ==="
exit
