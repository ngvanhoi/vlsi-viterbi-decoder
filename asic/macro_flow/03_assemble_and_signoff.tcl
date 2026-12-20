# Cadence Innovus 21.19 Chip Assembly (assembleDesign) & Clean Sign-off
setMultiCpuUsage -localCpu 8

# Assemble top + all 5 independently implemented partitions (no pre-restore freeDesign warning!)
assembleDesign \
    -topDir   ./asic/macro_flow/PTN/viterbi_top_pnr.enc.dat \
    -blockDir ./asic/macro_flow/PTN/fsm_controller_pnr.enc.dat \
    -blockDir ./asic/macro_flow/PTN/bmu_pnr.enc.dat \
    -blockDir ./asic/macro_flow/PTN/acsu_pnr.enc.dat \
    -blockDir ./asic/macro_flow/PTN/smu_re_pnr.enc.dat \
    -blockDir ./asic/macro_flow/PTN/min_selector_pnr.enc.dat

setDesignMode -process 130

# Save assembled netlist & full DEF so we can run a 100% clean sign-off MMMC session
set odir ./asic/macro_flow/results
set rdir ./asic/macro_flow/reports

saveNetlist $odir/viterbi_top_assembled_raw.v
defOut -floorplan -netlist -routing $odir/viterbi_top_assembled_raw.def
summaryReport -noHtml -outfile $rdir/assembled_raw_summary.rpt

puts "=== ASSEMBLE RAW EXPORT COMPLETE ==="
exit
