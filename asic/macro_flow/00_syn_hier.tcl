# Cadence Genus 21.19 Hierarchical Synthesis (auto_ungroup none) for viterbi_top
set_db init_lib_search_path /PDK/sky130_scl_9T_0.0.3/lib
set_db init_hdl_search_path ./rtl
set_db library sky130_ss_1.62_125_nldm.lib
set_db lef_library {/PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.tlef /PDK/sky130_scl_9T_0.0.3/lef/sky130_scl_9T.lef}
set_db information_level 6
set_db max_cpus_per_server 8
set_db auto_ungroup none

read_hdl -v2001 {bmu.v acsu.v smu_re.v min_selector.v fsm_controller.v viterbi_top.v}
elaborate viterbi_top
check_design -unresolved

read_sdc ./asic/constraints.sdc

set_db syn_generic_effort high
set_db syn_map_effort high
set_db syn_opt_effort high

syn_generic
syn_map
syn_opt

set outdir ./asic/macro_flow/syn
file mkdir $outdir

report_qor    > $outdir/genus_qor_hier.rpt
report_timing > $outdir/genus_timing_hier.rpt
report_area   > $outdir/genus_area_hier.rpt
report_power  > $outdir/genus_power_hier.rpt
report_gates  > $outdir/genus_gates_hier.rpt

# Per-submodule power reports
foreach inst {u_fsm u_bmu u_acsu u_smu u_min_sel} {
    report_power -inst $inst >> $outdir/genus_power_submodules.rpt
}

write_hdl > $outdir/viterbi_top_syn_hier.v
write_sdc > $outdir/viterbi_top_syn_hier.sdc

puts "=== GENUS HIER SYNTHESIS COMPLETE ==="
exit
