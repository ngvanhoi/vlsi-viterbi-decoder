# Implements a single partition in its own fresh Innovus session
set blk $env(PTN_BLK)
set is_seq $env(PTN_SEQ)

setMultiCpuUsage -localCpu 8
restoreDesign ./asic/macro_flow/PTN/${blk}.enc.dat $blk
setDesignMode -process 130

# Optimize placement (keep boundary pins and shared PG grid fixed)
setPlaceMode -fp false
place_opt_design

if {$is_seq == 1} {
    set_ccopt_property buffer_cells {CLKBUFX2 CLKBUFX4 CLKBUFX8}
    set_ccopt_property inverter_cells {CLKINVX1 CLKINVX2 CLKINVX4 CLKINVX8}
    set_ccopt_property target_max_trans 0.30
    set_ccopt_property target_skew 0.15
    catch {ccopt_design}
    catch {optDesign -postCTS}
    catch {optDesign -postCTS -hold}
}

# Route block (leave met5 free at top level when routing inside submodules)
setNanoRouteMode -quiet -routeWithTimingDriven true
setNanoRouteMode -quiet -routeWithSiDriven true
if {$blk ne "viterbi_top"} {
    setNanoRouteMode -quiet -routeTopRoutingLayer 4
}
routeDesign -globalDetail

if {$blk ne "viterbi_top"} {
    catch {optDesign -postRoute}
} else {
    setAnalysisMode -analysisType onChipVariation
    catch {optDesign -postRoute}
    catch {optDesign -postRoute -hold}
}

addFiller -cell {FILL64 FILL32 FILL16 FILL8 FILL4 FILL2 FILL1} -prefix FILLER -fitGap
ecoRoute -fix_drc

set rdir ./asic/macro_flow/reports
set odir ./asic/macro_flow/results
verify_drc -report $rdir/${blk}_drc.rpt
verifyConnectivity -type all -error 1000 -warning 50 -report $rdir/${blk}_conn.rpt
report_timing -max_paths 5 -late  > $rdir/${blk}_timing_setup.rpt
report_timing -max_paths 5 -early > $rdir/${blk}_timing_hold.rpt
report_area > $rdir/${blk}_area.rpt
summaryReport -noHtml -outfile $rdir/${blk}_summary.rpt

# Save block DB with DEF (recommended by Cadence UG for assembleDesign)
saveDesign -def ./asic/macro_flow/PTN/${blk}_pnr.enc

if {$blk ne "viterbi_top"} {
    write_lef_abstract $odir/${blk}.lef -stripePin -PGPinLayers {met1 met3 met4}
    streamOut $odir/${blk}.gds -libName DesignLib -units 1000 -mode ALL
}

puts "=== BLOCK ${blk} COMPLETE ==="
exit
