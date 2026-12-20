# Clean top-partition implementation (avoid pessimistic ETM buffer explosion)
setMultiCpuUsage -localCpu 8
restoreDesign ./asic/macro_flow/PTN/viterbi_top.enc.dat viterbi_top
setDesignMode -process 130

# Place top-level glue logic (output_gating) cleanly inside open core space
setPlaceMode -fp false
place_design

# Lightweight top CTS (only 3 sequential partitions + clk buffers)
set_ccopt_property buffer_cells {CLKBUFX2 CLKBUFX4 CLKBUFX8}
set_ccopt_property inverter_cells {CLKINVX1 CLKINVX2 CLKINVX4 CLKINVX8}
set_ccopt_property target_max_trans 0.30
set_ccopt_property target_skew 0.15
ccopt_design

# Route inter-partition nets using met2..met5 (avoid choking met1 rails in narrow channels)
setNanoRouteMode -quiet -routeWithTimingDriven false
setNanoRouteMode -quiet -routeWithSiDriven true
routeDesign -globalDetail

saveDesign -def ./asic/macro_flow/PTN/viterbi_top_pnr.enc
summaryReport -noHtml -outfile ./asic/macro_flow/reports/viterbi_top_clean_summary.rpt
puts "=== CLEAN TOP PARTITION COMPLETE ==="
exit
