set -eu
for d in "$@"; do
 (cd "$d"
 grep -q '^SYN9_DONE' genus.out
 if grep -q '^Error ' genus.out;then exit 1;fi
 workloads=continuous
 case "$d" in V5*|*/V6_override) workloads="continuous idle22";;esac
 for w in $workloads; do
   opts=()
   if [[ "$w" = idle22 ]]; then opts=(-define IDLE_CYCLES=11);fi
   xrun -64bit -access +r -timescale 1ns/1ps -top tb_viterbi_gls ${opts[@]:-} -define "VCD_OUT=\"gls/$w.vcd\"" ../pdk/sky130_scl_9T_2025_10/verilog/sky130_scl_9T.v syn/viterbi_top_syn_hier.v ../common/tb/tb_gls9.v -l gls/$w.log >gls/$w.out 2>&1
   tail -13 gls/$w.out
   grep -q '^GLS ALL TESTS PASSED' gls/$w.out
   grep -q '^TOTAL_PASS: 36100' gls/$w.out
   grep -q 'Instructor: PASS=1025 FAIL=0' gls/$w.out
 done)
done
