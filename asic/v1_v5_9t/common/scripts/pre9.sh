set -eu
for d in "$@";do (
cd "$d"
workloads=continuous
case "$d" in V5*|*/V6_override) workloads="continuous idle22";;esac
for w in $workloads;do
 grep -q '^GLS ALL TESTS PASSED' gls/$w.out
 grep -q '^TOTAL_PASS: 36100' gls/$w.out
 WORKLOAD=$w innovus -no_gui -init ../common/scripts/pre9.tcl -log power_mmmc/$w.log < /dev/null >power_mmmc/$w.out 2>&1
 grep -E '^POWER9_DONE|Total annotation coverage|value changes and|^\*\*ERROR' power_mmmc/$w.out|tail -8
 grep -q '^POWER9_DONE' power_mmmc/$w.out
done
);done
