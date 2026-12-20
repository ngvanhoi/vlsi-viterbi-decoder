restoreDesign ./asic/macro_flow/results/viterbi_top_macro.enc.dat viterbi_top
set_interactive_constraint_modes [all_constraint_modes -active]
set_propagated_clock [all_clocks]
setAnalysisMode -analysisType onChipVariation
setExtractRCMode -engine postRoute
extractRC
report_timing -max_paths 10 -late  > ./asic/macro_flow/reports/macro_timing_setup_prop.rpt
report_timing -max_paths 10 -early > ./asic/macro_flow/reports/macro_timing_hold_prop.rpt
puts "=== PROP STA CHECK COMPLETE ==="
exit
