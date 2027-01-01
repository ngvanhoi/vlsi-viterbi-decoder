set p [file normalize ../pdk/sky130_scl_9T_2025_10]
set cg $env(ENABLE_CG)
if {$cg != [string equal [file tail [pwd]] V6_override]} {error "CG scope mismatch"}
set_db init_lib_search_path $p/lib
set_db init_hdl_search_path ./rtl
set_db library sky130_ss_1.62_125_nldm.lib
set_db lef_library [list $p/lef/sky130_scl_9T.tlef $p/lef/sky130_scl_9T.lef $p/lef/sky130_scl_9T_phyCells.lef]
set_db information_level 6
set_db max_cpus_per_server 8
set_db auto_ungroup none
if {$cg} {
 set_db lp_insert_clock_gating true
 source override.tcl
}
read_hdl -v2001 {bmu.v acsu.v smu_re.v min_selector.v fsm_controller.v viterbi_top.v}
elaborate viterbi_top
if {$cg} {set_db [current_design] .lp_clock_gating_min_flops 4}
check_design -unresolved > syn/unresolved.rpt
read_sdc ../common/constraints/constraints.sdc
puts "CONFIG cg=[get_db lp_insert_clock_gating] period=[get_db clocks .period] hierarchy=[get_db auto_ungroup]"
set_db syn_generic_effort high
set_db syn_map_effort high
set_db syn_opt_effort high
foreach stage {generic map opt} {
  syn_$stage
  if {$cg} {report_clock_gating > syn/cg_$stage.rpt}
}
write_hdl > syn/viterbi_top_syn_hier.v
write_sdc > syn/viterbi_top_syn_hier.sdc
report_qor > syn/genus_qor_hier.rpt
report_area > syn/genus_area_hier.rpt
report_gates > syn/genus_gates_hier.rpt
report_timing -max_paths 10 > syn/genus_timing_hier.rpt
report_timing -from [all_registers] -to [all_registers] -max_paths 5 > syn/reg2reg.rpt
report_timing -from [all_registers] -to [all_outputs] -max_paths 5 > syn/reg2out.rpt
report_timing -from [all_inputs] -to [all_registers] -max_paths 5 > syn/in2reg.rpt
report_timing -unconstrained > syn/unconstrained.rpt
check_timing_intent -verbose > syn/check_timing_intent.rpt
report_power > syn/genus_power_hier.rpt
foreach inst {u_fsm u_bmu u_acsu u_smu u_min_sel} {
 report_power -inst $inst > syn/power_$inst.rpt
}
if {$cg} {
 report_clock_gating -detail > syn/cg_detail.rpt
 report_timing -group cg_enable_group_clk -max_paths 10 > syn/cg_setup.rpt
}
puts "SYN9_DONE"
exit
